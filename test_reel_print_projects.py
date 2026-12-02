"""Regression checks for two-piece native reel printer projects."""
import unittest
from unittest.mock import patch

import working_3mf


class ReelProjects(unittest.TestCase):
    def test_catalogue_keeps_both_halves_and_splits_larger_reels(self):
        with patch.object(working_3mf, 'publish_print_projects', return_value=[]) as publish:
            working_3mf.main()
        args=publish.call_args.kwargs
        self.assertTrue(args['full_catalogue'])
        rows=args['plates']
        self.assertEqual(len({p.part_id for p in rows}),4)
        self.assertEqual(len(rows),6)
        grouped={}
        for plate in rows:
            grouped.setdefault(plate.part_id,[]).extend(plate.pieces)
            for _,mesh in plate.pieces:
                self.assertAlmostEqual(mesh.bounds[0,2],0)
                self.assertTrue(mesh.is_watertight)
        self.assertTrue(all(len(pieces)==2 for pieces in grouped.values()))
        self.assertEqual(sorted(sum(p.part_id==identity for p in rows) for identity in grouped),[1,1,2,2])

    def test_filter_preserves_combined_collection(self):
        with patch.object(working_3mf, 'publish_print_projects', return_value=[]) as publish:
            working_3mf.main(filter='11_diameter')
        self.assertFalse(publish.call_args.kwargs['full_catalogue'])
        self.assertEqual(len(publish.call_args.kwargs['plates']),2)


if __name__=='__main__':unittest.main()
