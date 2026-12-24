# Changing the kit

Change it here and nowhere else. A change works in the next session, or after `/reload-plugins`. Before a push, run both test files; each takes under a minute:

```bash
python3 kit/hooks/test_setup.py
```

```bash
python3 scripts/test_install.py
```

`claude plugin validate .` checks the plugin's own files. After each new Claude model, read the kit again and take out what the model no longer needs.

## Feedback and contributions

If you run it, open an issue with your start-up numbers before and after, and anything the installer or the setup prompt got wrong on your machine. Pull requests that fix a wrong claim, a setting that has changed or a step that failed are welcome. Please name the Claude Code version you used.
