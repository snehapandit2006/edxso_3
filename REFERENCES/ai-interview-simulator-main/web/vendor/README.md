# web/vendor/

Intentionally empty of third-party libraries.

The AI Interview Simulator frontend is **zero-dependency** vanilla ES modules:
the competency radar is a hand-rolled SVG (`web/src/radar.js`), all UI is hand-
written, and the backend is pure Python standard library. There is no chart
library, framework, or CDN script to vendor.

This directory is kept (and committed) so the offline-first contract is explicit:
nothing is fetched from the network to render the app. If a future feature ever
needs a third-party asset, vendor it here and commit it — never load it from a CDN.
