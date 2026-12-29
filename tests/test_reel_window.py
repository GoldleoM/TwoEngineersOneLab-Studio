from datetime import datetime, timedelta
from unittest import TestCase
from release_check import check_time

class ReelWindow(TestCase):
    def test_window_only_applies_to_instagram(self):
        start=datetime.fromisoformat('2026-12-24T18:30:00+05:30')
        plan={'instagram':{'publish_until':(start+timedelta(minutes=10)).isoformat()}}
        for seconds in (-1,600,700):
            with self.assertRaises(ValueError):
                check_time(start.isoformat(),plan,start+timedelta(seconds=seconds),'Instagram Reels')
        for seconds in (0,1,599):
            now=start+timedelta(seconds=seconds)
            check_time(start.isoformat(),plan,now,'Instagram Reels')
            for platform in ('YouTube Shorts',None):
                with self.assertRaises(ValueError):
                    check_time(start.isoformat(),plan,now,platform)
        check_time(start.isoformat(),plan,start-timedelta(minutes=10),'YouTube Shorts')
        with self.assertRaises(ValueError):
            check_time(start.isoformat(),{},start,'Instagram Reels')

    def test_bad_window(self):
        start=datetime.fromisoformat('2026-12-24T18:30:00+05:30')
        for end in ('2026-12-24T18:40:00','2026-12-24T18:40:01+05:30',start.isoformat()):
            with self.assertRaises(ValueError):
                check_time(start.isoformat(),{'instagram':{'publish_until':end}},start,'Instagram Reels')
