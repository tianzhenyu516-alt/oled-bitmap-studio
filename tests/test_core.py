import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import core

P = [[1,0,0,0,0,0,0,0],
     [0,1,0,0,0,0,0,0],
     [0,0,0,0,0,0,0,1]]

class TestPack(unittest.TestCase):
    def test_horizontal_msb(self):
        self.assertEqual(core.pack(P, "horizontal_msb"), [0x80, 0x40, 0x01])
    def test_horizontal_lsb(self):
        self.assertEqual(core.pack(P, "horizontal_lsb"), [0x01, 0x02, 0x80])
    def test_vertical_lsb_ssd1306(self):
        data = core.pack(P, "vertical_lsb")
        self.assertEqual(data[0], 0x01)   # (0,0) -> bit0
        self.assertEqual(data[1], 0x02)   # (1,1) -> bit1
        self.assertEqual(data[7], 0x04)   # (7,2) -> bit2
    def test_vertical_msb(self):
        self.assertEqual(core.pack(P, "vertical_msb")[0], 0x80)
    def test_invert_flip_rotate(self):
        self.assertEqual(core.invert([[1,0]]), [[0,1]])
        self.assertEqual(core.flip_h([[1,0]]), [[0,1]])
        self.assertEqual(core.rotate90([[1,0],[0,0]]), [[0,1],[0,0]])
    def test_c_array(self):
        s = core.to_c_array("data", [0xFF, 0x00], 16, 1)
        self.assertIn("const unsigned char data[2]", s)
        self.assertIn("0xFF,0x00", s)
    def test_render_text_shape(self):
        px = core.render_text("A", None, 16, 16, 16)
        self.assertEqual((len(px), len(px[0])), (16, 16))
        self.assertTrue(any(any(r) for r in px))

if __name__ == "__main__":
    unittest.main()

class TestTargets(unittest.TestCase):
    def test_all_targets_export(self):
        import targets
        px = [[1,0],[0,1]]
        for t in targets.TARGETS:
            out = targets.export(t, "bmp", px)
            self.assertIn("bmp", out, t)
    def test_stm32_vertical_lsb(self):
        import targets
        out = targets.export(list(targets.TARGETS)[0], "bmp", [[1]+[0]*7]+[[0]*8]*7)
        self.assertIn("0x01", out)

class TestCompose(unittest.TestCase):
    def test_place(self):
        c = core.compose(4, 3, [([[1,1],[1,0]], 1, 1)])
        self.assertEqual(c[1], [0,1,1,0])
        self.assertEqual(c[2], [0,1,0,0])
