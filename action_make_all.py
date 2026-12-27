"""Rebuild the complete active catalogue, previews and documentation."""
from catalogue import build, cli
def main(**kwargs):
    if any(key in kwargs for key in ('export_extras','export_stl','verify_solidcraft','solidcraft_context')):
        raise ValueError('Use action_make_solidcraft.py for individual native export options; make-all builds the complete catalogue')
    if 'run_solidcraft' in kwargs and kwargs['run_solidcraft'] not in (True,'working_scad'):
        raise ValueError('run_solidcraft must keep the configured production route enabled; use catalogue.py docs for documentation only')
    return build(part_filter=kwargs.get("filter", ""), workers=kwargs.get("workers", 2),
                 native=kwargs.get("run_solidcraft", False), legacy_actions=kwargs.get("run_action", False),
                 populate=kwargs.get("run_oomp_populate", True), slice_profiles=kwargs.get("slice_profiles", False))
if __name__ == "__main__":
    cli()
    import working_showcase
    working_showcase.main(render=True)
