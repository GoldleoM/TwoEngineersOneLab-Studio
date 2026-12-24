"""Regression checks run in temporary folders. No accounts required."""
import datetime
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import channel as c
import channel_art
import release_check
import models

class Studio(unittest.TestCase):
    def setUp(self):
        self.plan=c.read(c.ROOT/'examples/episode.json')
        self.folder=TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path=Path(self.folder.name)/'001-lights'/'episode.json'
        self.path.parent.mkdir()
        c.save(self.path,self.plan)

    def test_example(self):
        c.validate(self.plan,self.path)
        self.assertFalse(self.plan['schedule'])
        self.assertEqual(self.plan['stage'],'test')
        self.assertFalse(self.plan['youtube_channel_id'] or self.plan['instagram_username'])
        original=c.media_id(self.plan,self.path)
        self.plan['shots'][1]['props']['bits']=4
        self.assertNotEqual(original,c.media_id(self.plan,self.path))

    def test_scenes(self):
        for key in sorted(channel_art.SCENES):
            shot=dict(scene=key,start=0,end=4,cues=[0,1,2],label='EXAMPLE',nodes=['off','on'],props={})
            for t in (.1,1.2,3.7):
                with self.subTest(scene=key,time=t):
                    frame=channel_art.render(dict(shots=[shot],caps=[]),t,.25)
                    self.assertEqual(frame.width(),180)

    def test_guardrails(self):
        for invalid in [dict(scene='unknown'),dict(fx=[[20,'click_001']]),
                        dict(fx=[[1,'../bypass']]),dict(punch=[12,1,20,20])]:
            data=c.read(self.path)
            data['shots'][0].update(invalid)
            with self.assertRaises(ValueError):c.validate(data,self.path)

    def test_private_art_revision(self):
        self.plan['shots'][1]['props']['module']='001-lights'
        with self.assertRaises(ValueError):c.validate(self.plan,self.path)
        scene=self.path.parent/'scene.py'
        scene.write_text('def draw(*args): pass')
        c.validate(self.plan,self.path)
        before=c.media_id(self.plan,self.path)
        scene.write_text('def draw(*args): return None')
        self.assertNotEqual(before,c.media_id(self.plan,self.path))
        self.plan['shots'][1]['props']['module']='../../elsewhere'
        with self.assertRaises(ValueError):c.validate(self.plan,self.path)

    def test_no_implicit_permission(self):
        now=datetime.datetime.now().astimezone()
        review=dict(review_id='1'*64,schedule=(now+datetime.timedelta(days=1)).isoformat())
        with patch.object(release_check,'ROOT',self.path.parent.parent), \
             patch.object(release_check,'plans',return_value={'001-lights':self.path}), \
             patch.object(release_check,'current',return_value=review):
            with self.assertRaisesRegex(ValueError,'production'):
                release_check.check('001-lights','1'*12,now)
            self.plan['stage']='production'
            c.save(self.path,self.plan)
            with self.assertRaisesRegex(ValueError,'approval'):
                release_check.check('001-lights','1'*12,now)

    def test_model_install(self):
        src=self.path
        dst=src.with_name('model.bin')
        models.fetch(src.resolve().as_uri(),dst,models.digest(src))
        self.assertEqual(models.digest(dst),models.digest(src))

    def test_new_without_accounts(self):
        root=self.path.parent.parent
        with patch.object(c,'ROOT',root),patch.object(c,'EP',root/'episodes'):
            c.new_episode('002-test','story')
            data=c.read(c.plans()['002-test'])
            self.assertEqual(data['narrator'],'default')
            self.assertEqual(data['youtube_channel_id'],'')
            self.assertFalse(data['schedule'])
            with self.assertRaises(FileExistsError):c.new_episode('002-test','story')
