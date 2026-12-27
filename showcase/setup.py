"""Arrange this project in millimetres. The studio supplies the Blender primitives."""
PART = ROOT / "parts" / "oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth"


def arrange(**kwargs):
    bench(234,-1.45)
    for z,n,angle in [(0,1,0),(9,2,180)]:
        mesh(PART/f"part_{n}/3dpr.stl",pos=(0,0,z),rot=(angle,0,0))
    for r in range(24,47):
        loop("Belt edge","black",(0,0,2.1),r,.52)
    for z in range(2,8):loop("Belt","rubber",(0,0,z),46.35,.56)
    box("Free belt","rubber",(72,-46.25,4.5),(144,1.45,5.8),.12)
    for j in range(72):
        box("2 mm pitch","black",(1+2*j,-45.25,4.5),(.94,.85,5.8),.16)
    for x,y,s in [(7.5,7.5,1),(-7.5,-7.5,1),(7.5,-7.5,-1),(-7.5,7.5,-1)]:
        rotation=(0 if s==1 else 180,0,0)
        hardware("cs10",(x,y,4.5+s*4.05),rotation,"black")
        hardware("nut3",(x,y,4.5-s*3.9),rotation)
    camera(222,(0,0,4),(.38,-1.4,1.04))
