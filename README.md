# Heart of the Mountain Editor

A small Windows desktop planner for the Heart of the Mountain tree.

## Download and run

Open the project's **Releases** page on GitHub and download `HOTM.exe` from the latest release. Double-click the file to run it. Python and a separate installation are not required.

Windows may show a SmartScreen warning for a newly published, unsigned app. Only run the executable downloaded from this project's GitHub Releases.

## Use

- Left-click a perk to cycle forward through its options.
- Right-click a perk to cycle backward.
- Use the scale menu to resize the window.
- Choose a COTM level to see its powder costs.

## Publish a release

Push the project files to a GitHub repository, then create and push a version tag, for example:

```powershell
git tag v1.0.0
git push origin v1.0.0
```

GitHub Actions will build `HOTM.exe` and attach it to a GitHub Release for that tag. The workflow can also be run manually from the repository's **Actions** tab; that run provides the executable as a downloadable workflow artifact.

## Run from source

The app currently targets Windows. To run it from source, install Python and the dependencies, then run:

```powershell
python -m pip install -r requirements.txt
python HOTM.py
```
