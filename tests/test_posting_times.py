"""The time report never writes a schedule or merges platforms."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import channel_learning as learning


class PostingTimes(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.path = self.root/'metrics.csv'
        self.fields = 'episode platform age format revision published_at engaged_views reach'.split()
        self.enterContext(patch.object(learning, 'snapshot', side_effect=lambda root,row:row['revision']=='verified'))

    def add(self, day, clock, value, platform='YouTube Shorts', age='24h', revision='verified', kind='story'):
        new = not self.path.exists()
        with self.path.open('a',newline='') as out:
            writer=csv.writer(out)
            if new:
                writer.writerow(self.fields)
            writer.writerow([str(out.tell()),platform,age,kind,revision,
                             f'2026-12-{day:02d}T{clock}+00:00',value,1000-value])

    def test_fresh_clone(self):
        output=' '.join(learning.upload_times(self.root))
        self.assertIn('18:30',output)
        self.assertIn('21:30',output)
        self.assertIn('13:00',output)
        self.assertNotIn('Highest observed',output)
        self.assertFalse(self.path.exists())

    def test_separate_platforms_and_offset(self):
        for day in range(1,4):
            for platform in ('YouTube Shorts','Instagram Reels'):
                self.add(day,'13:00',500,platform)
                self.add(day,'16:00',100,platform)
        output=learning.upload_times(self.root)
        leaders=[line for line in output if 'Highest observed' in line]
        self.assertEqual(len(leaders),2)
        self.assertIn('YouTube Shorts / story / 24h was 18:30 IST',leaders[0])
        self.assertIn('Instagram Reels / story / 24h was 21:30 IST',leaders[1])

    def test_ineligible_rows_cannot_make_a_winner(self):
        for day in (1,2,3):
            self.add(day,'13:00',10)
        for _ in range(4):
            self.add(1,'16:00',100)
        self.add(2,'16:00',100,age='7d')
        self.add(3,'16:00',100,kind='build')
        self.add(4,'16:00',100,revision='unknown')
        self.add(5,'17:45',100)
        self.assertNotIn('Highest observed',' '.join(learning.upload_times(self.root)))

    def test_tie(self):
        for day in (1,2,3):
            for clock in ('13:00','16:00'):
                self.add(day,clock,7)
        self.assertIn('tied',' '.join(learning.upload_times(self.root)))
