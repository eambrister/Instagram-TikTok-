# Cinematic compilation (quote-ready)

`cinematic-compilation.mp4` (720 × 1280, 18.7 s, H.264, no sound, no text). Four slow-motion shots alternating shoulder press and leg extension (IMG_9626 7–10.6 s and 20–23.6 s, IMG_9624 3–6.6 s and 15–18.6 s). Each shot is slowed to 70% speed with smooth frame interpolation and has a slow camera drift. Shots are joined by 0.5 s crossfades. Film grade: teal shadows, warm highlights, muted colour, grain. Thin black bars. Fades in from and out to black.

Leave the centre of the frame (between the bars) clear for the quote.

Rebuild: cut each segment with
`ffmpeg -ss S -t 3.6 -i SRC -vf "scale=766:1362,crop=720:1280:<drift>,setpts=PTS/0.7,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"`,
then join them with xfade plus the eq/colorbalance/curves/noise/drawbox grade chain.
