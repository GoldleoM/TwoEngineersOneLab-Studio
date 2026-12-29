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
