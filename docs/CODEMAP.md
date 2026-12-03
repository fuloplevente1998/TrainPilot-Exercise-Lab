# CODEMAP – Lab (Gemini-sablonok). Használd: rg -n + célzott sorok, ne teljes fájlolvasás.

Bekötés: `gemini-src/docs/design/468/video/pilot/scripts/build_exercise_scene.py` → tp_rig.AthleteRig → tp_templates_fix.override(spec) vagy tp_templates.TEMPLATE_BUILDERS → refine → tp_support.declare → tp_camera.auto_frame → tp_backdrop.apply.
QA: `tools/strict_qa.py` (NE módosítsd). CI-összegzés: `tools/ci_report.sh <run> [alap]`.

## batch_build_and_qa.py (115 sor)
- 16:def main():

## build_exercise_scene.py (64 sor)
- 23:def main():

## qa_universal.py (159 sor)
- 17:def eval_bvh(ob, depsgraph, exclude_fn=None):
- 33:def min_world_z(ob, depsgraph):
- 42:def run_qa(scn):
- 145:def main():

## tp_backdrop.py (87 sor)
- 11:BG_CENTER = (0.36, 0.36, 0.36)   # lineáris, a kép közepe fent
- 12:BG_EDGE = (0.17, 0.17, 0.17)     # a kép széle
- 13:FLOOR = (0.20, 0.20, 0.20)
- 14:ENV_GI = (0.45, 0.45, 0.45)
- 17:def _world(scn):
- 52:def _floor():
- 78:def _lights():
- 84:def apply(scn):

## tp_band.py (106 sor)
- 15:BAND_W = 0.032  # szalagszélesség (m)
- 16:BAND_T = 0.0035  # szalagvastagság (m)
- 17:POST_W = 0.09
- 18:DOOR_Z = 1.85  # e fölötti horgony ajtókeret felső tokjára kerül
- 21:def _ribbon(props, name, parent, target):
- 43:def build(props, anchors, tpl, targets=None):
- 77:def update(ob, p_start, p_end):
- 91:def update_all(segs, anchors, hand):

## tp_benches.py (781 sor)
- 20:def shift_root_to(rig, bone_pair, target, iters=3):
- 37:def build_bench_dip(rig, props, spec):
- 57:    def shoulder_target(u):
- 98:def build_assisted_pullup(rig, props, spec):
- 123:    def place(u):
- 165:def build_oh_triceps(rig, props, spec):
- 200:def build_back_extension(rig, props, spec):
- 240:    def pose(u):
- 289:def build_seated_calf(rig, props, spec):
- 302:    def pose():
- 330:    def foot_at(s, sx, phi_deg):
- 337:    def thigh_pose(s, A):
- 409:def build_cable_crunch(rig, props, spec):
- 465:def build_cable_seated(rig, props, spec):
- 511:    def pose(u):
- 576:def build_chest_supported_row(rig, props, spec):
- 617:def build_concentration_curl(rig, props, spec):
- 630:    def pose():
- 690:def build_hack_squat(rig, props, spec):
- 708:    def hip_at(u):
- 721:    def pose(u):

## tp_bike.py (104 sor)
- 12:CRANK = Vector((0.0, 0.04, 0.32))
- 13:CRANK_R = 0.17
- 14:PEDAL_X = 0.15
- 15:WHEEL_R = 0.30
- 16:BASE_TOP = 0.04
- 19:def tube(props, name, p0, p1, radius, parent, mat_key="dark", verts=16):
- 29:def torus(props, name, major, minor, loc, parent, mat_key="rubber"):
- 40:def wheel(props, name, hub, parent):
- 54:def saddle_mesh(props, name, center, parent):
- 64:def build_fitted_bicycle(props, saddle_top, saddle_y=0.28):

## tp_camera.py (322 sor)
- 24:FILL = 0.70  # a test kiterjedése a kép szűkebb tengelyén (a cél 60–75 %)
- 25:FILL_MAX = 0.75  # a test kitöltésének felső korlátja
- 26:FILL_MIN = 0.55  # nagy eszköznél ennyiig engedjük a testet kisebbre
- 27:MARGIN = 0.06  # a kép széleitől (a QA-kapu 3 %-ot követel)
- 28:AZ_STEPS = (0.0, 15.0, -15.0, 30.0, -30.0, 45.0, -45.0, 60.0, -60.0)
- 29:OCC_KEEP = 0.06  # e takarási pontszám alatt a sablon iránya marad
- 30:AZ_COST = 0.002  # pontszám-büntetés fokonként (a sablon irányához közelebbi a jobb)
- 31:THIN = ("EQ_Cable.", "EQ_Band.")
- 32:HEAD = ("head", "neck", "jaw", "eye")
- 35:def _held_names(scn):
- 53:def _world_verts(ob, dg):
- 65:def _dirs(n=1000):
- 72:DIRS = _dirs()
- 75:def _hull_pts(P):
- 84:def _eq_bvh(objs, dg):
- 103:class _Proj:
- 116:    def ndc(self, P, c, R):
- 123:def _rot(vdir):
- 128:def _center(pr, P, T, R, dist, it=30):
- 148:def _ext(v):
- 153:def _solve_dist(pr, P, T, R, limit):
- 165:def _inside(v, m):
- 172:def _fit(pr, body, union, R):
- 194:def _occlusion(scn, R, c, frames, eq, samp, head_mask):
- 225:def auto_frame(rig, spec):
- 270:    def cand(off):

## tp_floor_hold.py (343 sor)
- 19:ELBOW_Z = 0.052  # könyökízület-közép a padló fölött alkartámaszban (a könyök bőre a padlón)
- 20:KNEE_Z = 0.056  # térdízület-közép térdelésnél (térdkalács a padlón)
- 21:HOVER_KNEE_Z = 0.115  # bear crawl: térdízület ~6 cm-es térdréssel
- 24:def _hips(rig):
- 28:def _hold_frames(frames):
- 32:def _forearm_hand(rig, s, E, d, c):
- 44:def build_plank(rig, props, spec):
- 85:def build_side_plank(rig, props, spec):
- 143:def build_mountain_climber(rig, props, spec):
- 217:def _quad_base(rig, c, kz, hand_y=-0.56, hip_gap=0.0):
- 231:def build_bear_crawl(rig, props, spec):
- 295:def build_bird_dog(rig, props, spec):

## tp_floor_support.py (562 sor)
- 27:FLAT_PALM = (0.0, 0.0, 1.0)  # lásd a modul leírását: ez a tenyér-lefelé helyzet
- 28:CLEAR = 0.005  # kéz legalsó pontja a felület fölött (a megoldó FLOOR_CLEAR = 4 mm fölött)
- 29:EXT_MAX = 78.0  # tervezett csuklófeszítés (a megoldó WRIST_FLEX = 80° határa alatt, nem billenti a tenyeret)
- 30:FINGER_DEG = 10.0  # ujjak a tenyér síkjában (nyugalomban a háló ujjai a tenyérhez képest felfelé állnak)
- 31:THUMB_DEG = -20.0  # a hüvelykujj a tenyér síkjába (nyugalomban a tenyér alá lóg)
- 37:def _rest(rig):
- 45:    def h(n):
- 88:def curl_symmetric(rig, deg, thumb_deg):
- 102:def prep(rig):
- 114:def flat_hand(rig, s, fdir=(0.0, -1.0, 0.0), surface_z=0.0, xy=None):
- 130:def wrist_of(rig, s):
- 135:def set_trunk(rig, H, up, front, head_deg=0.0):
- 162:def wrist_angles(rig, s, elbow, wrist):
- 173:def toes_down(rig, s, beta_deg=12.0, surface_z=0.0):
- 181:def toe_pivot(rig, s, beta_deg, contact_xy, surface_z=0.0):
- 191:def toe_contact(rig, s):
- 197:def key(rig, frame, elbows=None, knees=None, extra=()):
- 212:def _mid(d):
- 216:def _line_body(c, S, A, leg_k=0.975):
- 223:def _cam(rig, sub=None):
- 231:def _elbow_dir(sx, flare_deg, up=0.25):
- 240:PUSH = {
- 255:def _fdir(cfg, sx):
- 261:def _top_shoulder(rig, c, W, sides, ext=EXT_MAX, k=0.975, lean=None, dev=28.0):
- 271:    def shoulder(dy):
- 293:def build_pushup(rig, props, spec):
- 398:def build_pike(rig, props, spec):
- 447:def build_archer(rig, props, spec):
- 506:def build_plyo_pushup(rig, props, spec):

## tp_limbs.py (128 sor)
- 11:STRAIGHT = ("lowerleg02", "lowerarm02")
- 16:KEEP_FREE = {
- 20:def configure(rig):
- 35:def _rot_about(p, origin, axis, ang):
- 40:def toe_dir(rig, s):
- 52:CHAINS = {"knee": ("upperleg01", "lowerleg01", "lowerleg02"), "elbow": ("upperarm01", "lowerarm01", "lowerarm02")}
- 55:def joint_error(rig, key, s, direction):
- 81:def track_pole(rig, key, s, direction, iters=6):
- 92:def knee_error(rig, s, direction=None, out_deg=0.0):
- 102:def track_knees(rig, sides=("L", "R"), direction=None, out_deg=0.0, iters=6):
- 116:def keyframe_tracked(rig, frame, extra=(), sides=("L", "R"), direction=None, out_deg=0.0, elbows=None):

## tp_lunge.py (254 sor)
- 27:TOE_DOWN = ((0.0, -0.6, -0.8), (0.0, 0.8, -0.6))  # hátsó láb lábujjon: lábujj előre-le, talp hátra-le
- 30:def _flat(rig, s, toe=(0.0, -1.0, 0.0)):
- 34:def _toes(rig, s):
- 39:def _alt_lunge_timeline(frames):
- 49:def _dumbbells_at_sides(rig, s, sx, hip_y, hip_z):
- 55:def build_lunge(rig, props, spec):
- 169:def build_leg_plyo(rig, props, spec):
- 180:    def F(f):

## tp_machines.py (849 sor)
- 24:def seg_len(rig, side, names):
- 28:def upper_arm(rig, s):
- 32:def forearm(rig, s):
- 36:def thigh(rig, s):
- 40:def shin(rig, s):
- 44:def lock_twist(rig, prefixes=("upperarm02", "upperleg02", "lowerarm02", "lowerleg02")):
- 54:def grip_fingers(rig, deg=66.0, thumb_deg=50.0):
- 60:def aim_rotation(direction, axis="Z"):
- 66:def rod(props, name, p0, p1, radius, mat_key="steel"):
- 74:def lever(props, name, radius, length, mat_key="steel"):
- 79:def stretch_lever(props, name, pivot, target, radius=0.022, mat_key="steel"):
- 92:def key_lever(ob, pivot, end, frame):
- 104:def hub(props, name, center, axis, radius=0.045, length=0.08, mat_key="dark"):
- 111:def dense_timeline(P, sub=2):
- 126:def loop_close(rig, objs):
- 143:ARM_ABOVE_PAD = 0.062
- 144:TOP_BEHIND = 0.07  # a párna felső éle legfeljebb ennyivel a váll alatt (a lejtő mentén)  # a felkar-középvonal a párnafelszín fölött (felkar-sugár + bőr; a QA átfedés-kapuja méri)
- 147:def build_preacher(rig, props, spec):
- 168:    def pose_seated():
- 177:    def place_legs():
- 220:    def set_arms(u):
- 289:LOW_BACK = ("spine01", "spine02", "pelvis")
- 290:UP_BACK = ("spine04", "spine05", "clavicle", "shoulder")
- 293:def fit_backrest(rig, pose, angles, gap=0.006):
- 321:def seat_handles(props, rig, seat, sides=("L", "R"), dx=0.25, dy=0.06, dz=0.08):
- 337:def hold_handle(rig, s, p, finger_dir=(0.0, 0.0, -1.0)):
- 350:RAIL_DEG = 45.0
- 351:RAIL_X = 0.34
- 352:ANKLE_H = 0.078  # boka a talp fölött (nyugalmi lábfej)
- 353:BALL_F = 0.147  # lábujjtő a boka előtt
- 356:def build_leg_press(rig, props, spec):
- 371:    def pose():
- 390:    def hip_ankle(knee_deg):
- 394:    def plate_dist_flat(knee_deg, s):
- 403:    def foot_calf(phi_deg, s, Pd):
- 410:    def plate_dist_calf(phi_deg, s, knee_deg=158.0):
- 417:    def plate_at(u):
- 422:    def set_legs(u):
- 504:PIVOT = {
- 514:def _arc(pivot, a, b, u):

## tp_pose_targets.py (15 sor)
- 4:def joint_position(rig, bone, side=None):
- 10:def forearm_grip(rig, side, elbow, direction, palm):

## tp_props.py (408 sor)
- 12:class PropFactory:
- 46:    def empty(self, name, loc=(0.0, 0.0, 0.0), parent=None, size=0.06):
- 56:    def box(self, name, size_xyz, loc=(0.0, 0.0, 0.0), parent=None, mat_key="dark", bevel=0.006):
- 74:    def cylinder(
- 107:    def build_barbell(self, prefix="EQ_Barbell", bar_len=2.10, plate_radius=0.18, plate_w=0.04, ez_bar=False):
- 176:    def build_dumbbell(self, name="EQ_Dumbbell.L", parent=None, head_radius=0.072, head_w=0.065, handle_len=0.13):
- 193:    def build_kettlebell(self, name="EQ_Kettlebell.L", parent=None, body_r=0.095):
- 218:    def build_bench(self, incline_deg=0.0, center_y=0.15, bench_h=0.45, seat_drop=0.0):
- 238:    def build_hyperextension_bench(self, angle_deg=45.0):
- 250:    def build_preacher_bench(self):
- 262:    def build_rack_and_bar(self, bar_z=2.15, width=1.18, y_pos=-0.10, with_safety=False, safety_z=0.82):
- 281:    def build_dip_station(self, bar_z=1.22, width=0.58):
- 293:    def build_plyo_box(self, loc=(0.0, -0.58, 0.0), size_xyz=(0.62, 0.52, 0.45)):
- 303:    def build_cable_station(self, anchor_locs, rope_ends=False, bar_width=0.0, tower_y=None):
- 346:    def update_cable_segment(cable_ob, p_start, p_end):
- 355:    def build_band_setup(self, anchor_locs):
- 369:    def build_bicycle(self):

## tp_rig.py (1064 sor)
- 23:def signed_angle(u, v, normal):
- 32:def rest_pole_angle(arm, base, tip, pole_dir):
- 43:class AthleteRig:
- 114:    def empty(self, name, loc=(0.0, 0.0, 0.0), parent=None, size=0.04, display="SPHERE"):
- 177:    def wrist_euler_for_dirs(self, side, finger_dir, palm_dir):
- 203:    def foot_euler_for_dirs(self, side, toe_dir, up_dir=(0.0, 0.0, 1.0)):
- 220:    def curl_fingers(self, deg=62.0, thumb_deg=45.0):
- 234:    def reset_pose(self):
- 240:    def rotate_bone_world(self, bone_name, axis, angle_deg):
- 251:    def set_root_transform(self, hip_pos, pitch_deg=0.0, yaw_deg=0.0, roll_deg=0.0):
- 269:    def pose_spine_and_head(
- 385:    def hold(self, ob, sides=("L", "R")):
- 393:    def attach(self, ob):
- 421:    def signed_gap(self, objs, groups=None, offset=(0.0, 0.0, 0.0)):
- 455:    def rest_body_on(self, objs, direction, gap=0.006, groups=None, iters=5):
- 468:    def fit_equipment(self, ob, pads, direction, gap=0.006, groups=None, iters=5):
- 538:    def ground_foot(self, s, surface_z=0.0):
- 552:    def solve_frame(self, extra_objects=()):
- 903:    def frame_problems(self):
- 932:    def refine_inbetweens(self, passes=5, budget=40):
- 1014:    def keyframe_all(self, frame, extra_objects=(), solve=True):
- 1038:    def smooth_fcurves(self, extra_objects=()):
- 1055:    def setup_camera(self, default_loc=(2.85, -2.25, 1.35), default_aim=(0.0, 0.0, 0.85), default_lens=45):

## tp_squat.py (199 sor)
- 23:BOTTOM = {
- 33:TURN = {"goblet": 20.0, "kb_goblet": 20.0}
- 39:def _toe(sx, deg):
- 44:def build_squat(rig, props, spec):

## tp_studio.py (47 sor)
- 8:STUDIO_OBJECTS = ["Stúdiópadló", "Area", "Area.001", "Area.002"]
- 9:PIVOT_OBJECTS = ["Talplemez", "Csapágybak", "Csapágybak.001"]
- 12:def append_from(blend, names, collection):
- 21:def setup_render(scene, res=(784, 576), fps=24, samples=48):
- 43:def collection(scene, name):

## tp_support.py (139 sor)
- 16:SEAT = ("pelvis", "upperleg01", "root")
- 17:LYING = ("spine", "pelvis", "breast", "clavicle", "shoulder", "root")
- 18:HIP_PAD = ("upperleg", "pelvis", "root")
- 19:BENCH = ("EQ_Bench_Pad", "EQ_Bench_BackPad", "EQ_Bench_Seat")
- 22:SUPPORT = {
- 55:def lookup(spec):
- 61:def declare(scene, spec):
- 78:HEAD = ("head", "neck", "jaw")
- 79:SETTLE = {
- 86:SETTLE_GAP = 0.006
- 89:def _settle_key(spec):
- 95:def settle(rig, spec, gap=SETTLE_GAP):
- 128:def install_settle(rig, spec):
- 134:    def solve_frame(extra_objects=()):

## tp_templates.py (2644 sor)
- 16:def _rep_timeline(P):
- 50:def _lerp(a, b, u):
- 54:def _lerp_vec(va, vb, u):
- 58:def _side_u(u, side, mode="bilateral"):
- 72:def _alternate_timeline(P):
- 93:def build_pushup(rig, props, spec):
- 215:def build_hold_floor(rig, props, spec):
- 320:def build_core(rig, props, spec):
- 464:def build_bridge(rig, props, spec):
- 532:def build_bench_work(rig, props, spec):
- 669:def build_overhead(rig, props, spec):
- 763:def build_raise_shrug(rig, props, spec):
- 845:def build_curl(rig, props, spec):
- 982:def build_rows_and_kickback(rig, props, spec):
- 1174:def build_squat_and_hinge(rig, props, spec):
- 1413:def build_lunge(rig, props, spec):
- 1513:def build_calf(rig, props, spec):
- 1603:def build_hang_and_dip(rig, props, spec):
- 1717:def build_cable_and_band(rig, props, spec):
- 1945:def build_kettlebell_special(rig, props, spec):
- 2016:SEAT_GROUPS = ("pelvis", "upperleg01", "spine01", "spine02")
- 2019:def _seat_and_back(rig, frame, seat_hands=False):
- 2037:def build_machines(rig, props, spec):
- 2341:def build_plyometric(rig, props, spec):
- 2443:def build_cycles(rig, props, spec):
- 2591:TEMPLATE_BUILDERS = {

## tp_templates_fix.py (441 sor)
- 16:FLOOR_SEAT = ("pelvis", "upperleg01")
- 19:def seat_on_floor(rig, groups=FLOOR_SEAT, gap=0.006):
- 30:def twist_spine(rig, axis, deg):
- 46:def build_russian_twist(rig, props, spec):
- 84:UPPER_ARM_R = 0.085  # felkar-középvonal a párnafelszín fölött (mért: 72 mm-nél a könyök felőli felkar 11 mm-t ért a párnába)
- 87:def build_preacher(rig, props, spec):
- 105:    def pose_seated():
- 111:    def shoulder_height():
- 172:def build_one_arm_row(rig, props, spec):
- 209:def build_cycling(rig, props, spec):
- 271:LYING_PAD = ("spine", "pelvis", "breast", "clavicle", "shoulder", "root", "upperleg")
- 274:def build_lying_leg_curl(rig, props, spec):
- 339:def build_hip_adduction(rig, props, spec):
- 387:OVERRIDES = {
- 396:_SQUAT_SUBS = {"squat-free": ("bodyweight_squat", "goblet", "db_squat", "db_front_squat", "kb_goblet",
- 417:_BENCH_FNS = {"build_bench_dip", "build_assisted_pullup", "build_oh_triceps", "build_back_extension", "build_seated_calf", "build_cable_crunch", "build_cable_seated", "build_chest_supported_row", "build_concentration_curl", "build_hack_squat"}
- 440:def override(spec):

## validate_all_specs.py (63 sor)
- 9:def main():

## OVERRIDES (sablon → építő)
- 397:                              "prisoner_squat", "single_leg_squat"),
