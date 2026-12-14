import unittest
from clearance import closest


class Segments(unittest.TestCase):
    def distance(self,a,b,expected):
        for path in ([a,b],[b,a]):
            d,k,t,i,x,y=closest(path,[[0,0]],2)
            self.assertAlmostEqual(d,expected)
            self.assertAlmostEqual(sum((x-y)**2),d*d)
            self.assertTrue(0<=t<=1)

    def test_crossing_no_sample_inside(self):
        self.distance([-4,0],[3,0],0.)

    def test_touch_corner(self):
        self.distance([0,2],[2,0],0.)

    def test_oblique_corner_minimum(self):
        self.distance([1,3],[3,1],2**.5)

    def test_end_face(self):
        self.distance([4,.2],[1.7,0],.7)

    def test_degenerate(self):
        self.distance([0,0],[0,0],0.)
        self.distance([0,-2],[0,-2],1.)

    def test_parallel(self):
        self.distance([2,3],[2,-3],1.)

    def test_second_segment_and_cell(self):
        d,k,t,i,*_=closest([[0,1],[3,1],[3,5]],[[0,-5],[4.6,3]],2)
        self.assertEqual((k,i),(1,1))
        self.assertAlmostEqual(d,.6)
