# Apps

Give each app a folder with a short lowercase name. For example, a dispatch demo could use this layout.

```text
apps/dispatch-demo/
  README.md
  tests/
  public/
    index.html
    app.js
    styles.css
```

The entire repository is public. Keep private work and credentials elsewhere.

1. Put the files the browser needs in `public/`. Use relative paths such as `./app.js` so the app also works under a GitHub Pages project URL. An app with its own compiler can build into this folder.
2. Commit the browser files alongside the app. The site build uses the files directly and runs no app-specific installers or build scripts.
3. Run `python3 tools/build.py` from the repository root and preview `/apps/dispatch-demo/` on the [local server](../CONTRIBUTING.md#preview).

Each build refreshes `dist/apps/` from the apps that have a `public/index.html`. Edit the originals under `apps/`. Removing an app's `public/` folder retires its route on the next build.

Add links to the app where they make sense. An app that needs a running backend can link to a separately hosted service.
