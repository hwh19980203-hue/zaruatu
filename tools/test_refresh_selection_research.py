import unittest
import pandas as pd
from refresh_selection_research import norm, compare_labels

class RefreshSafetyTests(unittest.TestCase):
    def test_missing_parents_do_not_merge_unrelated_products(self):
        d=norm(pd.DataFrame([
            dict(店铺='A',站点='美国',ASIN='B0FIRST001',SKU='one',父ASIN='-',品名='木质字母',标题='wood letter'),
            dict(店铺='A',站点='美国',ASIN='B0SECOND01',SKU='two',父ASIN='-',品名='泳圈',标题='pool float'),
        ]))
        self.assertEqual(d['组合ID'].nunique(),2)
        self.assertEqual(d['严格木质'].tolist(),[True,False])

    def test_duplicate_operating_key_stops_join(self):
        record=dict(店铺='A',站点='美国',ASIN='B0FIRST001',SKU='one',父ASIN='P')
        with self.assertRaisesRegex(ValueError,'经营键重复'):
            norm(pd.DataFrame([record,record]))

    def test_loss_and_decline_are_not_interchangeable(self):
        self.assertEqual(compare_labels({'毛利润_近期':-1,'毛利润_旧YTD':10}),'旧YTD非负、近期负利润')
        self.assertEqual(compare_labels({'毛利润_近期':5,'毛利润_旧YTD':-1}),'旧YTD负、近期非负，待核实修复')
        self.assertIn('不能据此认定停售',compare_labels({'毛利润_近期':float('nan'),'毛利润_旧YTD':-1}))

if __name__=='__main__':unittest.main()
