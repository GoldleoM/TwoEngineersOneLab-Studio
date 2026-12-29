"""Use fake account metadata, a disposable workspace and stubbed network calls."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import channel
import channel_accounts as cfg
import instagram_connect as ig
import instagram_upload as api
import release_check
import uploader


class Config(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.env = self.root/'.env'

    def test_bootstrap_and_preserve(self):
        (self.root/'tests').mkdir()
        (self.root/'.env.example').write_text('YOUTUBE_CHANNEL_ID=\n')
        with patch('builtins.print'):
            cfg.initialize(self.root)
            self.assertEqual(cfg.load(self.root), {})
            original = 'INSTAGRAM_USERNAME=Demo\nINSTAGRAM_ACCOUNT_ID=1234'
            self.env.write_text(original)
            cfg.initialize(self.root)
            self.assertEqual(self.env.read_text(), original)
        self.assertEqual(cfg.load(self.root)['instagram_username'], 'demo')
        with patch.multiple(channel, ROOT=self.root, EP=self.root/'episodes'):
            channel.new_episode('111-test', 'story')
            plan=channel.read(channel.plans()['111-test'])
            self.assertEqual(plan['instagram']['account_id'], '1234')
            self.assertIsNone(plan['schedule'])
            self.assertFalse(plan['instagram']['publish_until'])

    def test_malformed_or_sensitive_fields_rejected_without_echo(self):
        for bad in ('TOKEN=private-example', 'INSTAGRAM_ACCOUNT_ID=private-example',
                    'INSTAGRAM_USERNAME=demo\nINSTAGRAM_USERNAME=private-example'):
            self.env.write_text(bad)
            with self.assertRaises(ValueError) as e:
                cfg.load(self.root)
            self.assertNotIn('private-example', str(e.exception))

    def test_legacy_conflict(self):
        (self.root/'local').mkdir()
        channel.save(self.root/'local/accounts.json', {'instagram_username':'alpha'})
        self.assertEqual(cfg.load(self.root)['instagram_username'], 'alpha')
        self.env.write_text('INSTAGRAM_USERNAME=beta')
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            cfg.load(self.root)


class MetaResponse(TestCase):
    @patch('instagram_upload.requests.post')
    def test_binary_error_keeps_codes_only(self, request):
        request.return_value.status_code = 400
        request.return_value.ok = False
        request.return_value.json.return_value = dict(error=dict(
            type='ProcessingFailedError', code=100, error_subcode=12345, message='private detail'))
        with self.assertRaisesRegex(ValueError, 'binary upload.*400.*100.*12345') as exc:
            api.post('https://example.invalid/', 'private', b'video', upload=True)
        self.assertNotIn('private', str(exc.exception))


class Instagram(TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.multiple(channel,ROOT=self.root,EP=self.root/'episodes',OUT=self.root/'media'))
        self.enterContext(patch.object(release_check,'ROOT',self.root))
        self.enterContext(patch.object(ig,'destination',return_value=('example','1234')))
        self.enterContext(patch('builtins.print'))
        self.slug='111-example'
        self.rev='a'*12
        self.args=[self.slug,self.rev]
        self.path=self.root/'episodes'/self.slug/'episode.json'
        self.path.parent.mkdir(parents=True)
        self.clock=datetime.now(timezone.utc)
        self.media=self.root/'media'/self.slug/channel.MOVIE
        self.media.parent.mkdir(parents=True)
        self.media.write_bytes(b'reviewed video bytes')
        self.options=dict(account_id='1234',timing=cfg.WINDOW,share_to_feed=True,thumb_offset=500,
                          publish_until=(self.clock+timedelta(minutes=5)).isoformat())
        channel.save(self.path,dict(stage='production',instagram_username='example',instagram=self.options))
        self.review=dict(episode=self.slug,review_id='a'*64,profile='TwoEng',plan=channel.digest(self.path),
                         checks=dict(seconds=9),files={channel.MOVIE:channel.digest(self.media)},
                         schedule=(self.clock-timedelta(minutes=1)).isoformat(),
                         posts={'Instagram Reels':'AI-generated narration.'})
        self.enterContext(patch.object(release_check,'current',return_value=self.review))
        self.folder=self.root/'releases'/self.slug/self.rev
        self.folder.mkdir(parents=True)
        self.approval=self.folder/'approval.json'
        channel.save(self.approval,dict(owner='Aaron',confirmation='fixture',approved=True,
                                       checks_resolved=True,review_id=self.review['review_id']))
        self.enterContext(patch.object(api.twoeng,'resolve'))
        self.saved=self.enterContext(patch.object(ig,'saved_token',return_value='IGdummy'))
        self.graph=self.enterContext(patch.object(ig,'read_graph'))
        self.post=self.enterContext(patch.object(api,'post'))

    def test_offline_by_default(self):
        uploader.main(['instagram',*self.args])
        self.saved.assert_not_called()
        self.graph.assert_not_called()
        self.post.assert_not_called()

    def test_status_checks_existing_upload_only(self):
        self.graph.side_effect = [dict(user_id='1234', username='example'),
            dict(data=[dict(quota_usage=0)]), dict(status_code='ERROR', status='2207003',
            video_status=dict(uploading_phase=dict(status='error', bytes_transferred=0,
            source_file_size=0, errors=[dict(code=123, message='private detail')])))]
        report = uploader.main(['instagram-status', '42'])
        self.assertEqual(report['status'], 2207003)
        self.assertEqual(report['uploading_phase']['errors'], [{'code': 123}])
        self.assertNotIn('private', str(report))
        self.post.assert_not_called()

    def test_invalid_container_rejected_before_login(self):
        with self.assertRaises(ValueError):
            uploader.main(['instagram-status', '42/media'])
        self.saved.assert_not_called()

    def test_status_fallback(self):
        self.graph.side_effect = [ValueError('unsupported field'), dict(status_code='FINISHED')]
        self.assertEqual(api.progress_report('graph', '42', 'dummy'), {'status_code':'FINISHED'})
        self.post.assert_not_called()

    def test_binary_failure_saved_without_publishing_or_restarting_at_zero(self):
        progress = dict(status_code='IN_PROGRESS', video_status=dict(
            uploading_phase=dict(bytes_transferred=0, source_file_size=0)))
        self.graph.side_effect = [dict(data=[]), progress, dict(data=[]), progress]
        self.post.side_effect = [dict(id='42', uri='https://rupload.facebook.com/ig-api-upload/v27.0/42'),
                                 ValueError('binary upload failed')]
        with patch.object(ig,'verify'):
            with self.assertRaisesRegex(ValueError, 'binary upload failed'):
                api.run(*self.args, publish=True)
            attempt = channel.read(self.folder/'instagram-attempt.json')
            self.assertEqual(attempt['diagnostics']['uploading_phase']['bytes_transferred'], 0)
            self.assertFalse((self.folder/'Instagram Reels.json').exists())
            with self.assertRaisesRegex(ValueError, 'Unverified transfer'):
                api.run(*self.args, publish=True, resume=True)
        self.assertEqual(self.post.call_count, 2)

    def test_requires_approval(self):
        self.approval.unlink()
        with self.assertRaisesRegex(ValueError,'approval'):
            uploader.main(['instagram',*self.args,'--publish'])
        self.saved.assert_not_called()
        self.post.assert_not_called()

    def test_wrong_account(self):
        self.graph.return_value={'user_id':'1234','username':'other'}
        with self.assertRaisesRegex(ValueError,'mismatch'):
            api.run(*self.args,publish=True)
        self.post.assert_not_called()

    def test_duplicate_and_drift(self):
        with patch.object(ig,'verify'):
            self.graph.return_value={'data':[{'caption':'AI-generated narration.'}]}
            with self.assertRaisesRegex(ValueError,'duplicate'):
                api.run(*self.args,publish=True)
            self.graph.return_value={'data':[]}
            self.media.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Master changed'):
                api.run(*self.args,publish=True)
        self.post.assert_not_called()

    def test_mocked_publish_once(self):
        self.graph.side_effect=[dict(user_id='1234',username='example'),dict(data=[dict(quota_usage=0)]),
            dict(data=[]),dict(status_code='FINISHED'),dict(user_id='1234',username='example'),
            dict(data=[dict(quota_usage=0)]),dict(id='55',username='example',media_product_type='REELS',
            caption='AI-generated narration.',permalink='https://www.instagram.com/reel/demo/',timestamp='test')]
        self.post.side_effect=[dict(id='42',uri='https://rupload.facebook.com/ig-api-upload/v27.0/42'),
                               dict(success=True),dict(id='55')]
        uploader.main(['instagram',*self.args,'--publish'])
        self.assertEqual(channel.read(self.folder/'Instagram Reels.json')['status'],'published')
        with self.assertRaisesRegex(ValueError,'record exists'):
            api.run(*self.args,publish=True)
        self.assertEqual(self.post.call_count,3)
