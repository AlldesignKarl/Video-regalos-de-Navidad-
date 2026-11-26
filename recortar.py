"""Quita el fondo de las fotos (assets/fotos -> assets/recortes/*.png) con rembg."""
import glob, os, sys
from PIL import Image
from rembg import new_session, remove

model = sys.argv[1] if len(sys.argv) > 1 else "isnet-general-use"
out_dir = sys.argv[2] if len(sys.argv) > 2 else "assets/recortes"
sess = new_session(model)
for f in sorted(glob.glob("assets/fotos/*.jpg")):
    im = Image.open(f).convert("RGB")
    cut = remove(im, session=sess, post_process_mask=True)
    cut.save(os.path.join(out_dir, os.path.basename(f)[:-4] + ".png"))
    print("ok", f, flush=True)

