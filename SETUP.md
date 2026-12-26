# Setup

1. On GitHub, create a **public** repository named exactly `NUELRL` (skip if it exists). GitHub shows its README on your profile.
2. Unzip, then upload everything, keeping the folders. Git is the reliable way on Windows, because the hidden `.github` folder is easy to miss in the web uploader:

       git clone https://github.com/NUELRL/NUELRL.git
       (copy the unzipped files into the NUELRL folder; replace the old README if there is one)
       cd NUELRL
       git add .
       git commit -m "Add animated terminal profile"
       git push

3. Repository **Settings > Actions > General > Workflow permissions**: choose **Read and write permissions**.
4. **Actions** tab > **snake** > **Run workflow**. When it succeeds, edit README.md and delete the line `<!-- CONTRIBUTION SNAKE: ...` and the `-->` below `</picture>`.
5. Under each project in README.md, replace `PASTE_REPO_URL` and remove the `<!--` and `-->` around that line.

## Your photo
`assets/photo.png` will be publicly downloadable. It is only needed to rebuild the images. To keep it private, delete it and `.github/workflows/portrait.yml` before your first commit; the GIF still works.

## Rebuild locally (Windows)

    py -m pip install -r requirements.txt
    py scripts/generate_ascii.py
    py scripts/make_dashboard.py

Windows needs DejaVu Sans Mono Bold (`DejaVuSansMono-Bold.ttf`) installed, or uses Consolas Bold.
The glasses, eyes, brows, mouth and cap text are positioned by hand for this photo, so a different photo needs new coordinates in the script.

## Tweaks (top of scripts/generate_ascii.py)
`FRAMES` and `MS` set loop length and speed; the two `np.sin` lines set the wave.
