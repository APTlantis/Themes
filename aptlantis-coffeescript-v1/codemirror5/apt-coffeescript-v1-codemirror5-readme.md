# Aptlantis-Coffeescript-v1 CodeMirror 5

Load the CSS and CodeMirror 5 core CSS, then set `theme: "apt-coffeescript-v1"`. Preview compatibility is pinned to CodeMirror 5.65.16. Keep completion popups inside the themed wrapper with `hintOptions: {container: editor.getWrapperElement()}` as in the preview. Load the relevant editor addons for their UI styles.

Serve apt-coffeescript-v1-codemirror5-examples.html over local HTTP (ES modules need HTTP). All preview dependencies are bundled; see vendor/browser-themes/manifest.json for exact versions, hashes and licenses. Node is needed only to rebuild vendor assets, never for Python theme generation. Browser evidence does not establish acceptance in downstream applications. No installation, activation or publication is performed.
