"""Numerical, behavioral and end-to-end checks for T6, B1 and B2."""
import ast
import inspect
import unittest
import cv2 as cv
import numpy as np
from makeup import core
from makeup.compare import compare
from bonus_data import ROOT, AR_WORDS, EN_WORDS, arabic_board, bent_board
from ar_wordsearch.arabic import AR, DOTS, scores_ar
from ar_wordsearch.engine import Engine
from ar_wordsearch.grid import detect
from ar_wordsearch.paths import free_paths
from ar_wordsearch.search import load_words


class MakeUp(unittest.TestCase):
    def test_only_numpy(self):
        for node in ast.walk(ast.parse(inspect.getsource(core))):
            if isinstance(node,ast.Import):
                self.assertEqual([x.name for x in node.names],['numpy'])
            if isinstance(node,ast.ImportFrom):
                self.assertTrue(node.module.startswith('numpy'))

    def test_exact_and_degenerate(self):
        p = np.array([[10,10],[120,11],[110,80],[11,90]],float)
        H = np.array([[1.1,.07,21.],[.05,.95,17.],[.001,.002,1.]])
        np.testing.assert_allclose(core.dlt(p,core.project(p,H)),H,atol=1e-8)
        line = np.column_stack((np.arange(4),np.zeros(4)))
        with self.assertRaises(ValueError):
            core.dlt(line,line)

    def test_rgb_warp_and_border(self):
        a = np.arange(60,dtype=np.uint8).reshape(4,5,3)
        self.assertTrue(np.array_equal(core.warp(a,np.eye(3),(5,4)),a))
        H = np.array([[1.,0.,.5],[0.,1.,-.25],[0.,0.,1.]])
        np.testing.assert_allclose(core.warp(a,H,(7,5)),cv.warpPerspective(a,H,(7,5)),atol=1)

    def test_ncc(self):
        a = np.arange(30).reshape(5,6)
        self.assertAlmostEqual(core.ncc(a*3+12,a)[0,0],1.)
        self.assertEqual(core.ncc(np.ones_like(a),a)[0,0],0.)
        self.assertTrue(np.all(core.ncc(a,np.ones((2,2)))==1))

    def test_connectivity(self):
        a = np.eye(4,dtype=np.uint8)
        self.assertEqual(core.components(a,4)[0],5)
        self.assertEqual(core.components(a,8)[0],2)

    def test_against_opencv(self):
        for name in ['example_1.png','example_2.jpg']:
            result = compare(cv.imread(str(ROOT.parent/'examples'/name),0))
            self.assertLess(result['dlt_vs_opencv_rmse_px'],.001)
            self.assertEqual(result['ransac_inliers'],60)
            self.assertLess(result['ransac_true_rmse_px'],.3)
            self.assertLess(result['warp_mae'],.2)
            self.assertLess(result['ncc_max_abs'],.0001)
            self.assertTrue(result['identical_partition'])
            self.assertFalse(any(result['morph_mismatches'].values()))


class Bonus(unittest.TestCase):
    def test_arabic_letters_and_dots(self):
        frame = cv.imread(str(ROOT/'arabic.png'),0)
        self.assertEqual(set(''.join(arabic_board())),set(AR))
        scores,dots = scores_ar(detect(frame).warp(frame),10,10,True)
        np.testing.assert_array_equal(dots,[[DOTS[ch] for ch in row] for row in arabic_board()])
        self.assertEqual(scores.shape,(10,10,28))
        self.assertEqual(load_words(ROOT/'arabic.txt','ar'),AR_WORDS)
        with self.assertRaises(ValueError):
            load_words(ROOT/'arabic.txt','en')

    def test_rtl_and_rotation(self):
        image = cv.imread(str(ROOT/'arabic.png'))
        for k in range(4):
            e = Engine(AR_WORDS,lang='ar')
            e.process(np.rot90(image,k),True)
            self.assertEqual(e.board,arabic_board())
            self.assertIn((0,-1),[p['direction'] for p in e.found['كتاب']['paths']])
            self.assertTrue(all(x['status']=='exact' for x in e.found.values()))
            self.assertEqual(e.report()['cells'][0]['top3'][0][0],e.board[0][0])

    def test_shared_prefix_and_no_reuse(self):
        result = free_paths(['AB','XC'],['AB','ABC','ABCA','ACB','ABX'])
        for word in ('AB','ABC','ACB','ABX'):
            self.assertEqual(len(result[word]['paths']),1)
        self.assertEqual(result['ABCA']['status'],'absent')
        self.assertEqual(len(free_paths(['AA','AA'],['AAA'])['AAA']['paths']),24)

    def test_complete_paths(self):
        b = bent_board()
        paths = free_paths(b,EN_WORDS)
        self.assertEqual(sum(len(x['paths']) for x in paths.values()),19)
        for word,entry in paths.items():
            self.assertTrue(entry['paths'])
            for solution in entry['paths']:
                route = solution['cells']
                self.assertEqual(len(set(route)),len(word))
                self.assertEqual(''.join(b[i][j] for i,j in route),word)
                self.assertTrue(all(max(abs(r-i),abs(c-j))==1 for (r,c),(i,j)
                                    in zip(route,route[1:])))

    def test_cycle_without_rereading(self):
        e = Engine(EN_WORDS,free=True)
        a = cv.imread(str(ROOT/'bent.png'))
        for _ in range(6):
            e.process(a)
        self.assertEqual(e.state,'TRACK')
        self.assertEqual(e.board,bent_board())
        first = e.canvas.copy()
        e.next_path()
        self.assertFalse(np.array_equal(first,e.canvas))
        self.assertEqual(e.report()['displayed_path_index']['CAMERA'],1)
        for _ in range(3):
            e.next_path()
        np.testing.assert_array_equal(first,e.canvas)
        self.assertEqual(e.searches,1)
        self.assertEqual(e.reads,3)


if __name__=='__main__':
    unittest.main()
