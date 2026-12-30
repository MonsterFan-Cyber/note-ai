"""Behavioral checks for the engineering example, separate from the atlas."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "skills/note-draw/examples"
sys.path.insert(0, str(EXAMPLES))
from note_draw_examples.flash_attention import Config, geometry, loops, shared_buffers, tiled_forward


class EngineeringTests(unittest.TestCase):
    def test_chained_matmul_alignment(self):
        for c in (Config(), Config(11,7,4,3,3,2)):
            unit, f = geometry(c)
            # Q/S/O share query rows; KT/S share keys; V/O share output columns.
            self.assertEqual((f["Q"][1],f["Q"][3]), (f["S"][1],f["S"][3]))
            self.assertEqual((f["O"][1],f["O"][3]), (f["S"][1],f["S"][3]))
            self.assertEqual((f["KT"][0],f["KT"][2]), (f["S"][0],f["S"][2]))
            self.assertEqual((f["V"][0],f["V"][2]), (f["O"][0],f["O"][2]))
            self.assertAlmostEqual(f["Q"][2],f["KT"][3])
            self.assertAlmostEqual(f["S"][2],f["V"][3])
            self.assertLess(f["KT"][1]+f["KT"][3],f["S"][1])
            self.assertLess(f["V"][1]+f["V"][3],f["O"][1])
            self.assertAlmostEqual(unit*c.br, f["Q"][3]*c.br/c.n)

    def test_online_state_and_tail_blocks(self):
        rng = np.random.default_rng(907)
        for c in (Config(11,7,4,3,3,2), Config(1,1,4,3,3,2), Config(13,5,16,20,8,8)):
            for scale in (1,90):
                q,k,v = rng.normal(size=(3,c.n,c.d))
                q *= scale
                actual,lse,trace = tiled_forward(q,k,v,c)
                scores = q @ k.T/np.sqrt(c.d)
                m = scores.max(axis=1)
                e = np.exp(scores-m[:,None])
                np.testing.assert_allclose(actual, (e/e.sum(axis=1,keepdims=True))@v,atol=1e-10)
                np.testing.assert_allclose(lse,m+np.log(e.sum(axis=1)),atol=1e-10)
                self.assertEqual(len(trace), ((c.n+c.br-1)//c.br)*((c.n+c.bc-1)//c.bc))
                # Check every prefix, rather than only the final normalized answer.
                for step in trace:
                    i,ie = step["i"]
                    _,je = step["j"]
                    prefix = scores[i:ie,:je]
                    pm = prefix.max(axis=1)
                    pe = np.exp(prefix-pm[:,None])
                    np.testing.assert_allclose(step["m"],pm,atol=1e-10)
                    np.testing.assert_allclose(step["ell"],pe.sum(axis=1),atol=1e-10)
                    np.testing.assert_allclose(step["u"],pe@v[:je],atol=1e-10)
                    for axis in ("k","w"):
                        visits = [n for a,b in step[axis] for n in range(a,b)]
                        self.assertEqual(visits,list(range(c.d)))
        self.assertEqual(sum(shared_buffers(Config()).values()),65536)
        self.assertEqual([x[0] for x in loops(Config())], ["1","1.1","1.1.1","1.1.2"])
        for bad in (0,-1,True,1.5):
            with self.assertRaises(ValueError): Config(bk=bad)
        with self.assertRaises(ValueError): tiled_forward([[1]],[[1]],[[1]],Config())

    def test_separate_document_and_reproducible_export(self):
        with tempfile.TemporaryDirectory(prefix="engineering draw ") as temp:
            dest = Path(temp)/"figures"
            cmd = [sys.executable,"-B","-X","utf8",str(EXAMPLES/"note_draw_examples/flash_attention.py"),"--out",str(dest)]
            subprocess.run(cmd,check=True,capture_output=True)
            for name in ("overview","storage"):
                ET.parse(dest/(name+".svg"))
                self.assertTrue((dest/(name+".proof.png")).is_file())
            md = (dest/"pseudocode.md").read_text(encoding="utf8")
            for target in re.findall(r"\]\(([^)]+)\)",md):
                if not target.startswith("https:"):
                    self.assertTrue((dest/target).is_file(),target)
            report = json.loads((dest/"verification.json").read_text(encoding="utf8"))
            self.assertLess(report["max_output_error"],1e-10)
            self.assertLess(report["edge_case"]["max_output_error"],1e-10)
            self.assertEqual(report["edge_case"]["config"]["n"],11)
            png = (dest/"overview.png").read_bytes()
            subprocess.run([sys.executable,"-B",str(dest/"draw.py"),"--force"],cwd=temp,check=True,capture_output=True)
            self.assertEqual((dest/"overview.png").read_bytes(),png)
            # An existing output is preserved unless replacement is explicitly requested.
            (dest/"overview.svg").write_text("user drawing",encoding="utf8")
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertEqual((dest/"overview.svg").read_text(encoding="utf8"),"user drawing")
            self.assertEqual((dest/"overview.png").read_bytes(),png)


if __name__ == "__main__":
    unittest.main()
