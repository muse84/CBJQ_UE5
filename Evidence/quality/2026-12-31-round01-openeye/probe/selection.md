# Probe clip selection (round01 open-eye follow-up)

- Candidate tested: `dlg_stand01` -> `-CBJQMainFaceClip=dlg_stand01`
- Log confirms active face path: `/Game/CBJQ/Characters/girl001/Anims/Face/girl001_dlg_stand01` (body unchanged: `girl001_show_stand01`).
- Result image: `probe_dlg_stand01.png` — both eyes open (yellow irises visible), eyelid/socket shading visible on the unobstructed eye; same pose/camera/lighting as round01 face preset (camera log identical to round01 A/B/A2_face.log: loc X=173.200 Y=91.093 Z=153.337, rot Y=170.240619, fov 35.0).
- Selected for formal A/B/A2: `dlg_stand01`. Other candidates (`dlg_b_stand01`, `dlg_smile01`, `gacha_show01`) were not needed.
- Exit code 0, wall 19s, no timeout, no retry.
