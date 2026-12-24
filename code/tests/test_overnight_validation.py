"""Offline checks on independent diagnostics. No live desktop, models or game files."""
from pathlib import Path
import sys
import unittest
import tempfile
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import support_bounds
import transport_study
import mechanism_search
import field_generation
from local_search import acquire, lift_features


class IndependentChecks(unittest.TestCase):
    def test_control_must_be_visible(self):
        im=Image.new('RGB',(1920,1080),(46,49,56))
        self.assertRaises(RuntimeError,support_bounds.selected,im)
        draw=ImageDraw.Draw(im)
        draw.rectangle((1438,32,1450,42),fill='white')
        draw.rectangle((1522,32,1535,42),fill='white')
        self.assertFalse(support_bounds.selected(im))
        for q in ((1426,10),(1427,74),(1487,10),(1485,74)):
            im.putpixel(q,(217,25,35))
        self.assertTrue(support_bounds.selected(im))
        im.putpixel((1426,10),(46,49,56))
        self.assertRaises(RuntimeError,support_bounds.selected,im)
        self.assertRaises(RuntimeError,support_bounds.selected,im.resize((1600,900)))

    def test_wheel_pairs_are_followed_across_time(self):
        with tempfile.TemporaryDirectory() as d:
            structure=Path(d)/'cart.bsg'
            structure.write_text('<Machine><Blocks><Block id="0"/>'+'<Block id="2"/>'*3+'</Blocks></Machine>')
            path=Path(d)/'positions.csv'
            job={'csv_path':str(path),'prepared_bsg':str(structure)}
            # A rigid, uneven set of wheel spacings changes orientation.
            first='0,ID_2,0,0,0\n0,ID_3,2,0,0\n0,ID_4,9,0,0\n'
            second='1,ID_2,5,1,0\n1,ID_3,5,1,2\n'
            path.write_text(first+second)
            self.assertIsNone(transport_study.wheel_flex(job))
            path.write_text(first+second+'1,ID_4,5,1,9\n')
            self.assertAlmostEqual(transport_study.wheel_flex(job),0)
            path.write_text(first+second+'1,ID_4,5,1,11\n')
            self.assertAlmostEqual(transport_study.wheel_flex(job),2)

    def test_acquisition_is_finite_and_deterministic(self):
        x=lift_features([[1,2,3,4,175,0,0],[1,2,3,4,178,2,0]])
        y=[600,600]
        pool=np.repeat(x,4,axis=0)
        a=acquire(x,y,pool,6)
        self.assertEqual(a,acquire(x,y,pool,6))
        self.assertEqual(6,len({p[0] for p in a}))
        self.assertTrue(np.isfinite(np.array(a)).all())
        self.assertRaises(ValueError,acquire,x,[np.nan,1.],pool,1)

    def test_radial_cardinal_alignment(self):
        s=mechanism_search.radial_engine('medium',[4,1,0,1,170,0,0])
        cannons=[v for v in s['nodes'] if v.get('block')=='Water Cannon']
        torches=[v for v in s['nodes'] if v.get('block')=='Torch']
        self.assertEqual(len(cannons),4)
        self.assertEqual([v.get('twist',0) for v in cannons],[0,0,0,180])
        self.assertEqual([v.get('twist',0) for v in torches],[270,90,180,0])
        self.assertRaises(ValueError,mechanism_search.radial_engine,'soft',[4,1,1,1,170,0,0])

    def test_box_dimensions(self):
        from bridge_structures import box
        s=box([7,2,3,5,2,1,1,1,1])
        self.assertGreater(len(s['nodes']),75)
        self.assertRaises(ValueError,box,[7,2,7,5,2,1,1,1,1])

    def test_vehicle_sides_balance(self):
        for delta in (-1,0,1):
            p=field_generation.delivery(2,3,3,0,27,delta)
            self.assertEqual(sum(x['id']=='2' for x in p),12+2*delta)
            self.assertEqual([v['order_id'] for v in p],list(range(len(p))))
            self.assertTrue(all(r['parent']<r['order_id'] for r in p))


if __name__=='__main__':
    unittest.main()
