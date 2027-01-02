import unittest

from . import assist as a


class AssistTests(unittest.TestCase):
    def setUp(self):
        self.case = ("normal",16,2,50,1201,"rotate",0,0,0,False)
        log = ["pool 16 5120 524288", "writer 55 16 2 50 1201 0 3 0 0 0"]
        for p in range(16):
            log.append(f"producer {p} 103000000 -1 -1")
            for i in range(p,2048,16):
                t = i*50000
                w = a.width(i,1201)
                log.append(f"offer {i} {t} {w} {t} {t+1} {t+2} 1 {w} {w} 0 0")
        log.append("reader 55 16 2 50 1201 0 3 0 0 0")
        for r in range(2):
            log.extend([f"actor {r} 55 -1 -1 0 0 0 0","count 1024"])
            for i in range(1-r,2048,2):
                t = i*50000
                log.append(f"ack {i} 1 {a.width(i,1201)} {t+3} {t+4} {t+5}")
        self.log = "\n".join(log)

    def test_assignment(self):
        row = a.replay(self.case,[55,[],self.log])
        self.assertTrue(row["passed"])
        self.assertEqual(row["helped"],17408)
        with self.assertRaisesRegex(ValueError,"wrong reader"):
            a.replay((*self.case[:5],"fixed",*self.case[6:]),[55,[],self.log.replace("1201 0 3","1201 0 0")])

    def test_corruption(self):
        for old,new in (("actor 0 55","actor 0 54"),("ack 2 ","ack 0 "),("ack 0 1","ack 0 2"),
                        ("count 1024","count 1023"),("3 4 5\n","1 4 5\n"),
                        ("offer 0 0","offer 0 1"),("ack 2047","ack 2048")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                a.replay(self.case,[55,[],self.log.replace(old,new,1)])

    def test_workloads(self):
        rows = [bytes(a.width(i,s) for i in range(2048))
                for base in (1201,1301) for s in range(base,base+5)]
        self.assertEqual(len(set(rows)),10)
        for widths in rows:
            self.assertEqual([widths.count(n) for n in range(1,17)],[128]*16)
            for i in range(16):
                self.assertEqual(sum(widths[i::16]),1088)
