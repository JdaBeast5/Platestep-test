Test copy of Platestep

The test copy of Platestep, served at **test.platestep.app**. It shows the next release:
the `release-next` branch of [JdaBeast5/Training-Log](https://github.com/JdaBeast5/Training-Log),
republished within about 15 minutes of each merge there.

- It is a separate website, so its data, caches and installed app never mix with the real app's.
- It starts empty. To test with real data, export a backup in the real app's Settings and import it here.
- It runs only at test.platestep.app: on a github.io address (the real app's origin) it stops before the app starts and points there, so it can never touch the real app's data.
- It installs to the home screen as **Platestep Test**, with a TEST band on the icon and a TEST badge at the top of the screen.

## How it works

`.github/workflows/mirror.yml` runs every 15 minutes (and on demand from the Actions tab). When
`release-next` has changed, `mirror.py` copies the shipped files and applies the test labels
(app name, page and iOS titles, manifest name, icons, TEST badge). Each label must match exactly
once; if the source changed so one doesn't, the run fails and nothing is published.
`test_mirror.py` checks that, and runs before every build.

Nothing here changes the real app or its address.
