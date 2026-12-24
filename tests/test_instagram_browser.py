"""Exercise supervised release prompts without touching Brave or the clipboard."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import call, patch

import channel
import instagram_browser as ig
import release_check


class InstagramRelease(TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.multiple(channel, ROOT=root, EP=root/'episodes', OUT=root/'out'))
        self.enterContext(patch.object(release_check, 'ROOT', root))
        self.launch = self.enterContext(patch.object(ig.twoeng, 'launch'))
        self.copy = self.enterContext(patch.object(ig, 'copy_text'))
        self.prompt = self.enterContext(patch('builtins.input'))
        self.enterContext(patch('builtins.print'))
        now = datetime.now(timezone.utc)
        self.enterContext(patch.object(ig, 'datetime', wraps=datetime)).now.return_value = now
        episode = '099-example'
        revision = 'abcd12345678'
        self.args = (episode, revision)
        self.plan = channel.EP / episode / 'episode.json'
        self.plan.parent.mkdir(parents=True)
        channel.save(self.plan, dict(stage='production', instagram_username='example'))
        self.review = dict(episode=episode, profile='TwoEng', review_id=revision+'a'*52,
                           plan=channel.digest(self.plan), schedule=(now+timedelta(seconds=4)).isoformat(),
                           posts={ig.PLATFORM: 'AI-generated narration.'})
        self.enterContext(patch.object(release_check, 'current', return_value=self.review))
        folder = root / 'releases' / episode / revision
        folder.mkdir(parents=True)
        self.log = folder / 'Instagram Reels.json'
        self.approval = folder / 'approval.json'
        channel.save(self.approval, dict(owner='Aaron', approved=True, checks_resolved=True,
                                        confirmation='fixture', review_id=self.review['review_id']))

    def test_test_stage_and_local_check(self):
        ig.run(*self.args)
        channel.save(self.plan, dict(stage='test', instagram_username='example'))
        with self.assertRaisesRegex(ValueError, 'Test episodes'):
            ig.run(*self.args, True)
        self.launch.assert_not_called()
        self.copy.assert_not_called()

    def test_account_mismatch(self):
        self.prompt.return_value = 'other'
        with self.assertRaisesRegex(ValueError, 'Account mismatch'):
            ig.run(*self.args, True)
        self.copy.assert_not_called()

    def test_old_attempt_blocks_new_revision(self):
        old=self.log.parent.parent/'000000000001'/self.log.name
        old.parent.mkdir()
        channel.save(old,dict(status='unconfirmed'))
        with self.assertRaisesRegex(ValueError, 'record exists'):
            ig.run(*self.args,True)
        self.launch.assert_not_called()

    def test_withdrawn_approval(self):
        def prompts():
            yield 'example'
            yield ''
            channel.save(self.approval, dict(approved=False))
            yield ''
        self.prompt.side_effect = prompts()
        with self.assertRaisesRegex(ValueError, 'approval'):
            ig.run(*self.args, True)
        self.assertFalse(self.log.exists())

    def test_uncertain_result_blocks_retry(self):
        self.prompt.side_effect = ['example', '', '', '']
        with self.assertRaisesRegex(ValueError, 'Unconfirmed'):
            ig.run(*self.args, True)
        self.assertEqual(channel.read(self.log)['status'], 'unconfirmed')
        with self.assertRaisesRegex(ValueError, 'record exists'):
            ig.run(*self.args, True)
        self.launch.assert_called_once_with('instagram')

    def test_confirmed_link(self):
        self.prompt.side_effect = ['@Example', '', '', 'https://www.instagram.com/reel/test-1/?igsh=abc']
        ig.run(*self.args, True)
        movie = channel.OUT / self.args[0] / channel.MOVIE
        self.assertEqual(self.copy.call_args_list, [call(str(movie)), call('AI-generated narration.')])
        self.assertEqual(channel.read(self.log)['url'], 'https://www.instagram.com/reel/test-1/')
