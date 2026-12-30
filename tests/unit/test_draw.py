"""Independent invariants and integration tests for the shipped drawing skill."""
import json
from itertools import permutations
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
TOOLS=ROOT/"skills/note-draw/scripts"
sys.path.insert(0,str(TOOLS))
sys.path.insert(0,str(ROOT/"skills/note-draw/examples"))
import draw
from note_draw import Page,tiles,label,box
from note_draw import Partition
from note_draw_examples.gemm_plan import Plan
from note_draw_examples.pipeline import stages
from note_draw_examples.geometry import segment,crossings,slab,ray_triangle,optics
from note_draw_examples.gpu import verify_gemm
from note_draw_examples.numeric import lu
from note_draw_examples.flash_attention import online,dense,backward

class DrawTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix="note draw ")
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def test_project_script_without_examples(self):
        # A new topic can render with only scripts on the import path.
        script=self.root/"custom.py"
        script.write_text(
            "import sys\n"
            "from pathlib import Path\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "from note_draw import Page, matrix\n"
            "from note_draw import Partition\n"
            "assert Partition.uniform(5, 3).edges == (0, 3, 5)\n"
            "p = Page('CUSTOM', 'Project diagram', 'Independent inputs')\n"
            "matrix(p.panel(), [[1, 2], [3, 4]])\n"
            "p.save(Path(__file__).with_suffix(''), formats=('svg',))\n"
            "assert not any(k.startswith('note_draw_examples') for k in sys.modules)\n",
            encoding="utf8")
        subprocess.run([sys.executable,"-B","-I",str(script),str(TOOLS)],
                       cwd=self.root,check=True,capture_output=True)
        ET.parse(script.with_suffix(".svg"))

    def test_partition_and_storage(self):
        self.assertEqual(Partition.uniform(130,64).sizes,(64,64,2))
        for bad in [(),(1,0),(-1,),(.5,),(True,)]:
            with self.assertRaises(ValueError):Partition(bad)
        p=Plan.make()
        self.assertEqual(p.k.edges,(0,32,48,80))
        self.assertEqual(p.blocks(1,1,1),((slice(64,96),slice(32,48)),(slice(32,48),slice(64,112)),(slice(64,96),slice(64,112))))
        for order in permutations("ijk"):
            visits=list(p.traverse(order))
            self.assertEqual(set(visits),set(np.ndindex(2,2,3)))
            self.assertEqual(len(visits),12)
            self.assertEqual(visits[1]["ijk".index(order[-1])],1)
        with self.assertRaises(ValueError):list(p.traverse("ijj"))
        with self.assertRaises(ValueError):verify_gemm(Plan.make(k=[33]))
        for cfg in [p,Plan.make([1,4],[7,1],[2,1,5]),Plan.make([1],[1],[1])]:
            self.assertEqual(verify_gemm(cfg).shape,(sum(cfg.m.sizes),sum(cfg.n.sizes)))
        self.assertEqual(list(stages(3)),[(0,None),(1,0),(2,1),(None,2)])
        for write,read in list(stages(16))[1:-1]:
            self.assertNotEqual(write%2,read%2)

    def test_thread_and_load_coverage(self):
        lanes=np.arange(256)
        np.testing.assert_equal(np.sort((lanes[:,None]+256*np.arange(8)).ravel()),np.arange(2048))
        y,x=np.divmod(lanes,16)
        for h,w in [(64,64),(32,48),(1,7),(27,33)]:
            owners=np.zeros((h,w))
            for a,b in zip(y,x):
                owners[4*a:4*a+4,4*b:4*b+4]+=1
            np.testing.assert_equal(owners,1)

    def test_rectangular_attention_tiles(self):
        rng=np.random.default_rng(128)
        q,k,v=rng.normal(size=(3,11,5))
        for causal in [True,False]:
            for br,bc in [(1,1),(4,3),(3,7),(16,8)]:
                o,l,tr=online(q*90,k,v,br,bc,causal)
                ref,p=dense(q*90,k,v,causal)
                np.testing.assert_allclose(o,ref,atol=1e-10)
                np.testing.assert_allclose(p.sum(1),1)
                self.assertTrue(np.all(np.isfinite(l)))
                self.assertEqual(tr[0][0:2],(0,0))

    def test_backward_finite_differences(self):
        rng=np.random.default_rng(99)
        q,k,v,do=rng.normal(size=(4,5,3))
        for causal in (False,True):
            o,l,_=online(q,k,v,3,2,causal)
            grads=backward(q,k,v,o,l,do,3,2,causal)
            for x,g in zip((q,k,v),grads):
                for ix in np.ndindex(x.shape):
                    old=x[ix]
                    x[ix]=old+1e-5
                    plus=(dense(q,k,v,causal)[0]*do).sum()
                    x[ix]=old-1e-5
                    minus=(dense(q,k,v,causal)[0]*do).sum()
                    x[ix]=old
                    self.assertAlmostEqual(g[ix],(plus-minus)/2e-5,places=7)

    def test_lu(self):
        rng=np.random.default_rng(1)
        for n in (1,3,9):
            a=rng.normal(size=(n,n))
            p,l,u,_=lu(a)
            np.testing.assert_allclose(p.T@l@u,a)
            np.testing.assert_array_equal(np.diag(l),1)
            np.testing.assert_allclose(np.tril(u,-1),0,atol=1e-12)
        with self.assertRaises(ValueError):lu([[0.,0.],[1.,1.]])

    def test_geometry_degeneracy(self):
        tri=np.array([[0,0,0],[1,0,0],[0,1,0]],float)
        for o,d in [([0,0,1],[1,0,0]),([0,0,1],[0,0,1]),([1,1,1],[0,0,-1])]:
            self.assertIsNone(ray_triangle(np.array(o),np.array(d),tri))
        self.assertEqual(ray_triangle(np.array([.5,.5,1]),np.array([0,0,-1]),tri)[0],1)
        self.assertIsNone(slab([2,0,0],[0,1,0],[0]*3,[1]*3))
        self.assertEqual(slab([.5,0,0],[0,1,0],[0]*3,[1]*3),(0,1))
        self.assertIsNone(optics(50,1.5,1))
        self.assertAlmostEqual(optics(0,1.5,1),0)
        self.assertEqual(len(segment([0,0],[0,0],[0,0],[1,1])),1)
        poly=np.array([[0,0],[5,0],[5,5],[3,2],[0,5]])
        self.assertEqual(sorted(crossings(poly,1,2)),[3,3,5])
        self.assertIsNone(crossings(poly,3,2))

    def test_audit_and_proportions(self):
        p=Page("TEST","Collision","Example")
        ax=p.panel()
        centers=tiles(ax,[4,2],[3,2,1])
        self.assertEqual(centers[1,2],(5.5,5.))
        box(ax,0,0,1,1,"white")
        label(ax,.5,.5,"A","white")
        label(ax,.5,.5,"B")
        p.text(1.2,.4,"outside")
        issues=p.audit()
        self.assertEqual({s.split(":")[0] for s in issues},{"overlap","outside","contrast"})
        with self.assertRaises(ValueError):p.save(self.root/"bad")
        self.assertFalse(any(self.root.iterdir()))
        with self.assertRaisesRegex(ValueError,"MathText"):Page("CJK","测试 $x$","").audit()
        with self.assertRaisesRegex(ValueError,"Unpaired"):Page("TEST","$x","").audit()

    def test_atlas_coverage_and_layout(self):
        ids=[]
        for key,p in draw.pages("all"):
            ids.append(key)
            with self.subTest(page=key):self.assertEqual(p.audit(),[])
        self.assertEqual(len(set(ids)),37)
        self.assertEqual(len({k.split("-")[0] for k in ids}),32)
        self.assertEqual(len([s for s in ids if s.startswith("ai04")]),2)

    def test_cli_custom_blocks(self):
        spec=self.root/"plan.json"
        spec.write_text(json.dumps(dict(m=[48,5],n=[32,2],k=[8,17,5,10],focus=[1,0])))
        cmd=[sys.executable,"-B","-X","utf8",str(TOOLS/"draw.py"),"gpu01","--out",str(self.root),"--spec",str(spec),"--formats","svg"]
        subprocess.run(cmd,check=True,capture_output=True)
        self.assertEqual(len(list(self.root.glob("*.svg"))),4)
        spec.write_text('{"m":[0],"n":[1],"k":[1]}')
        self.assertNotEqual(subprocess.run(cmd+["--force"],capture_output=True).returncode,0)

    def test_repeatable_multiformat(self):
        p=next(draw.pages("cg01"))[1]
        for name in ("a","b"):
            p.save(self.root/name,["svg","png","pdf"],self.root/"proof")
        ET.parse(self.root/"a.svg")
        with Image.open(self.root/"proof/a.proof.png") as im:self.assertEqual(im.width,1260)
        for ext in ["svg","png","pdf"]:
            self.assertEqual((self.root/("a."+ext)).read_bytes(),(self.root/("b."+ext)).read_bytes())
