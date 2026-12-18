import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from collector import parse_post, account
class TestParser(unittest.TestCase):
    def test_post(self):
        self.assertEqual(parse_post("Like ♥ 34\nDownload ↓ 87\nShare ➤\nViews ◉ 174\n3 comments"),dict(likes=34,downloads=87,views=174,comments=3))
    def test_missing(self):
        self.assertEqual(parse_post("favorite 3\nget_app 21"),dict(likes="NA",downloads="NA",views="NA",comments="NA"))
    def test_account(self):
        self.assertEqual(account("CUoRI\nReputation: 2629\n27 posts\n45 comments\n563 subscribers"),dict(subscribers=563,reputation=2629,posts=27,comments=45))
if __name__=="__main__": unittest.main()
