import json
import unittest

from assess import assess, entry, interval, split, ZERO
from sources import FILES, Sample, collect


class Windows(unittest.TestCase):
    def test_count_drift_breaks_rest(self):
        prefix=[Sample(i,100*i,ZERO,ZERO,(int(i>0),0)) for i in range(4)]
        self.assertEqual(entry(prefix,0,50),'other')
        self.assertEqual(entry([Sample(i,100*i,ZERO,ZERO,(1,0)) for i in range(4)],0,50),'rest')

    def test_carry_requires_direction(self):
        prefix=[Sample(i,100*i,(144,150),(820,810)) for i in range(3)]
        self.assertEqual(entry(prefix,1,50),'reduced')
        self.assertEqual(entry(prefix,1,-50),'other')

    def test_gap_is_not_a_rest(self):
        prefix=[Sample(i,100*i,ZERO,ZERO) for i in range(4)]
        blocks=list(split(prefix+[Sample(5,500,(100,100),(10,10))]))
        self.assertFalse(blocks[0][0])
        self.assertEqual(assess('G4',1,*blocks[0],0)['steady'],'short')

    def test_opposite_direction(self):
        block=[Sample(i,i*100,(100,100),(270,-200)) for i in range(12)]
        r=assess('G4',1,[],block,1)
        self.assertEqual((r['initial_response'],r['steady'],r['opposite_n']),(0,'interrupted',7))

    def test_count_duration(self):
        samples=[Sample(i,i*100,(144,150),(0,10),(0,i),i*100) for i in range(5)]
        self.assertEqual(interval(samples,0),400)
        self.assertEqual(interval(samples,1),0)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.manifest=collect()
        cls.out={(key,i,side):assess(key,i,pre,blk,side) for key,rows in cls.rows.items()
                 for i,(pre,blk) in enumerate(split(rows),1) for side in (0,1)}

    def test_no_recount(self):
        self.assertEqual(len(self.out),290)
        self.assertEqual(sum(r['unique'] for r in self.manifest),22275)
        self.assertEqual(sum(r['overlap'] for r in self.manifest),365)
        for r in self.manifest:
            self.assertEqual(r['valid_rows']-r['duplicates']-r['overlap'],r['unique'])

    def test_against_original_reports(self):
        for key in ['lift15','floor15','turn20']:
            ref=FILES[key][1].with_name('observations.json')
            for i,step in enumerate(json.loads(ref.read_text())['motion'],1):
                for side in (0,1):
                    row=self.out[key,i,side]
                    self.assertEqual(row['pwm'],step['pwm'][side])
                    self.assertEqual(row['steady_n'],step['steady_samples'])
                    self.assertEqual(row['zero_n'],step['steady_zero_cps_counts'][side])
                    self.assertEqual(abs(row['cps']),step['steady_abs_cps_median'][side])

    def test_difference_between_start_and_keep(self):
        for i in (2,3):
            r=self.out['floor15',i,1]
            self.assertEqual((r['entry'],r['initial_response'],r['steady']),('rest',1,'interrupted'))
        events=[r for r in self.out.values() if r['surface']=='floor' and r['entry']=='rest'
                and abs(r['pwm'])==200 and r['steady']!='short']
        self.assertEqual(len(events),20)
        self.assertTrue(all(r['steady']=='continuous' for r in events))

    def test_five_percent(self):
        rows=[row for row in self.out.values() if row['pwm']==50]
        self.assertEqual(len(rows),5)
        self.assertTrue(all(r['entry']!='rest' for r in rows))
        self.assertEqual([r['steady'] for r in rows if r['entry']=='reduced'],['continuous']*3)
        self.assertEqual(self.out['19',31,1]['flat_count_ms'],2100)


if __name__=='__main__':
    unittest.main()
