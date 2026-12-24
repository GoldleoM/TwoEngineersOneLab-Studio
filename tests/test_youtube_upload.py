"""Offline tests. Never open a browser or contact Google."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import youtube_upload as y


class Upload(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.args = ('005-test', 'abcd12345678')
        self.log = root.joinpath('releases', *self.args, y.PLATFORM + '.json')
        self.log.parent.mkdir(parents=True)
        master = root / self.args[0] / y.channel.MOVIE
        master.parent.mkdir()
        master.write_bytes(b'approved')
        plan = root / 'episode.json'
        self.identity = 'UC' + 'x' * 22
        y.channel.save(plan, dict(youtube_channel_id=self.identity))
        self.enterContext(patch.multiple(y.channel, OUT=root, ROOT=root))
        self.enterContext(patch.object(y.channel, 'plans', return_value={self.args[0]: plan}))
        self.check = self.enterContext(patch.object(y.release_check, 'check'))
        self.check.return_value = dict(
            review_id='abcd12345678' + 'a'*52, episode=self.args[0], profile='TwoEng',
            plan=y.channel.digest(plan), files={y.channel.MOVIE: y.channel.digest(master)},
            title='Demo', posts={y.PLATFORM: 'AI-generated narration'},
            schedule='2099-01-01T10:00:00+05:30')
        self.connect = self.enterContext(patch.object(y, 'connect'))
        self.insert = self.connect.return_value.videos.return_value.insert

    def test_local(self):
        y.run(*self.args)
        self.connect.assert_not_called()
        self.assertFalse(self.log.exists())

    def test_schedule(self):
        self.insert.return_value.execute.return_value = dict(
            id='demo', snippet=dict(channelId=self.identity),
            status=dict(uploadStatus='uploaded', privacyStatus='private',
                        publishAt='2099-01-01T04:30:00Z'))
        y.run(*self.args, True)
        self.assertEqual(self.check.call_count, 2)
        self.assertEqual(self.insert.call_args.kwargs['body']['status'],
                         dict(privacyStatus='private', publishAt='2099-01-01T04:30:00+00:00'))
        self.assertEqual(y.channel.read(self.log)['status'], 'scheduled')

    def test_timeout(self):
        self.insert.return_value.execute.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            y.run(*self.args, True)
        self.assertEqual(y.channel.read(self.log)['status'], 'unconfirmed')
        with self.assertRaises(FileExistsError):
            y.run(*self.args, True)
        self.insert.return_value.execute.assert_called_once()

    def test_thumbnail_waits_for_processing_and_same_schedule(self):
        api=self.connect.return_value
        schedules=dict(publishAt='2099-01-01T04:30:00Z',privacyStatus='private')
        snippet=dict(channelId=self.identity,title='Demo',description='Test description')
        query=api.videos.return_value.list.return_value.execute
        query.side_effect=[dict(items=[dict(id='demo',status=schedules,snippet=snippet,
                          processingDetails=dict(processingStatus=s))]) for s in ('processing','succeeded')]
        upload=api.thumbnails.return_value.set
        upload.return_value.execute.return_value={'items':[{'default':{}}]}
        record=dict(id='demo',publishAt='2099-01-01T04:30:00+00:00',channel_id=self.identity)
        with patch.object(y.time,'sleep'):
            y.finish(api,self.log,record,dict(snippet=snippet),b'cover')
        self.assertEqual(query.call_count,2)
        self.assertEqual(upload.call_args.kwargs['videoId'],'demo')
        self.assertEqual(record['thumbnail'],'accepted')
        self.assertTrue(record['metadata_verified'])

    def test_wrong_schedule_blocks_thumbnail(self):
        api=self.connect.return_value
        api.videos.return_value.list.return_value.execute.return_value=dict(items=[dict(
            id='demo',snippet=dict(channelId=self.identity),status=dict(privacyStatus='private'))])
        record=dict(id='demo',publishAt='2099-01-01T04:30:00+00:00',channel_id=self.identity)
        with self.assertRaisesRegex(ValueError,'schedule'):
            y.finish(api,self.log,record,{},b'cover')
        self.assertEqual(record['status'],'unconfirmed')
        api.thumbnails.assert_not_called()

    def test_cover_and_metadata_bound_to_plan(self):
        plan=y.channel.plans()[self.args[0]]
        cover=y.channel.OUT/self.args[0]/'cover.jpg'
        cover.write_bytes(b'approved cover')
        y.channel.save(plan,dict(youtube_channel_id=self.identity,youtube=dict(
            selfDeclaredMadeForKids=False,categoryId='28',defaultLanguage='en',cover_sha256=y.channel.digest(cover))))
        self.check.return_value['plan']=y.channel.digest(plan)
        body=y.prepare(*self.args)[2]
        self.assertEqual(body['snippet']['categoryId'],'28')
        self.assertFalse(body['status']['selfDeclaredMadeForKids'])
        cover.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'Cover has changed'):
            y.prepare(*self.args)

    def test_approval_revoked(self):
        self.check.side_effect = [self.check.return_value, ValueError('revoked')]
        with self.assertRaisesRegex(ValueError, 'revoked'):
            y.run(*self.args, True)
        self.insert.return_value.execute.assert_not_called()

    def test_wrong_account(self):
        with patch.object(y, 'InstalledAppFlow'), patch.object(y, 'build') as build, \
                patch.object(Path, 'is_file', return_value=True), patch.object(y.webbrowser, 'register'):
            api = build.return_value
            api.channels.return_value.list.return_value.execute.return_value = dict(
                items=[dict(id='wrong', snippet=dict(title=y.NAME))])
            with self.assertRaisesRegex(ValueError, 'identity mismatch'):
                self.real_connect(self.identity)
            api.videos.assert_not_called()

    def test_channel_display_spacing_and_id(self):
        api=self.connect.return_value
        api.channels.return_value.list.return_value.execute.return_value=dict(
            items=[dict(id=self.identity,snippet=dict(title='Two Engineers One Lab'))])
        self.assertEqual(y.identity(api,self.identity),self.identity)
        with self.assertRaisesRegex(ValueError,'identity mismatch'):
            y.identity(api,'UC'+'y'*22)

    real_connect = staticmethod(y.connect)
