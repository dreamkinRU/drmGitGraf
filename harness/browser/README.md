# Isolated Studio browser evidence

The workflow checks out immutable Studio source at `9f31b7dfeb7f3226071e128a2d66d6c07613eaef` and verifies tree `cb7b2e1839fe4da70583a75af17514a66ef3f738`. It builds the desktop frontend and drmRender plugin in the throwaway checkout, then runs the two **original** Python Playwright Chromium fixtures without modifying either upstream test. `desktop-browser.py` mocks Tauri invoke; therefore this evidence **does not attest to native IPC**. `render-monitor-browser.py` tests original plugin DOM/SVG surfaces, not the native desktop host.

Screenshots and test output are diagnostic artifacts, not approved visuals or release proof. A failed screenshot comparison must not overwrite approved reference images. Checks on GitGraf never replace mandatory Studio platform gates, and no CI reuse or performance improvement is inferred merely from these fixtures.
