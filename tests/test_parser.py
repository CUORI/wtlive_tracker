import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from collector import parse_post, account, core_complete, latest_snapshots, scheduled_due
from datetime import datetime, timezone, timedelta
class TestParser(unittest.TestCase):
    def test_post(self):
        self.assertEqual(parse_post("Like ♥ 34\nDownload ↓ 87\nShare ➤\nViews ◉ 174\n3 comments"),dict(likes=34,downloads=87,views=174,comments=3))
    def test_no_share_or_comments(self):
        r=parse_post("Like\n57\nDownload\n254\nViews\n489")
        self.assertEqual(r,dict(likes=57,downloads=254,views=489,comments="NA"))
        self.assertTrue(core_complete(r,{"post_type":"camouflage"}))
    def test_image_no_share(self):
        r=parse_post("Like\n4\nViews\n21")
        self.assertEqual(r,dict(likes=4,downloads="NA",views=21,comments="NA"))
        self.assertTrue(core_complete(r,{"post_type":"image"}))
        self.assertFalse(core_complete(r,{"post_type":"camouflage"}))
    def test_latest_does_not_replace_core_with_incomplete(self):
        first=dict(post_id="1",status="verified",views="489",likes="57",downloads="254",comments="3")
        newer=dict(first,status="partial",views="500",comments="NA")
        bad=dict(newer,downloads="NA")
        self.assertEqual(latest_snapshots([first,newer,bad],{})["1"],newer)
    def test_schedule_gate(self):
        now=datetime.now(timezone.utc)
        prev=lambda minutes,status:{"generated_at":(now-timedelta(minutes=minutes)).isoformat(),"health":{"status":status}}
        self.assertFalse(scheduled_due(prev(30,"partial"),now))
        self.assertTrue(scheduled_due(prev(60,"partial"),now))
        self.assertTrue(scheduled_due(prev(30,"degraded"),now))
        self.assertFalse(scheduled_due(prev(10,"degraded"),now))
    def test_missing(self):
        self.assertEqual(parse_post("favorite 3\nget_app 21"),dict(likes="NA",downloads="NA",views="NA",comments="NA"))
    def test_account(self):
        self.assertEqual(account("CUoRI\nReputation: 2629\n27 posts\n45 comments\n563 subscribers"),dict(subscribers=563,reputation=2629,posts=27,comments=45))
if __name__=="__main__": unittest.main()

