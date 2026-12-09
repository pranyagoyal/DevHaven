# PickLocal 3.0 — role selection and vendor approval
A quick-commerce-inspired, pickup-only storefront for local shops. Python 3.9+; no dependencies or API keys. SQLite reservation backend extended with explicit vendor approval.

## Run (Windows / VS Code)
1. Stop the previous Streamlit app with Ctrl+C in its terminal.
2. Extract this ZIP to a new folder and open the folder containing app.py in VS Code.
3. In Terminal > New Terminal run `python app.py` (or `py app.py`). **Do not use streamlit run.**
4. Open http://localhost:8501 if it does not open automatically. Keep the terminal running.
If port 8501 is busy, run `python app.py --port 8502` and open http://localhost:8502.

## Demo
Choose **I'm a customer** on the welcome screen. Search milk, compare stores, add to cart, select a pickup slot and accept the simulated deposit policy. Submit a request and see Awaiting acceptance in My orders. Click Switch role, choose **I'm a shopkeeper**, select the matching store and Accept order (or Reject order). Acceptance retains the stock hold; rejection releases stock and refunds the simulated deposit. Mark the accepted order ready. Switch back to customer, open My orders and copy the pickup code, then return to the seller hub and Verify pickup. Pending requests expire at the scheduled slot if not accepted; accepted orders retain the original 10-minute grace period. Orders screens automatically refresh every 10 seconds when visible, and switching roles refreshes immediately. Use Inventory to adjust stock or add a product. Demo clock can advance time to show expiration and stock release. Clock reset does not undo expired bookings. A cart is limited to one shop; switching shops asks for confirmation. Location defaults to a fictional neighbourhood; browser GPS is optional, and may show no shops because there is no real vendor data. No location is persisted to SQLite. Distances are straight-line, not routes. No real money or authentication. Updates/expiry occur on API refresh, not in the background. Use locally with fictional data only. Product illustrations are generic vector art, not real product photos.

## Files
- app.py: standard-library HTTP server and API
- index.html: responsive shopping UI, CSS and JavaScript
- store.py: SQLite persistence and reservation logic
- test_store.py: 17 backend unit tests (`python -m unittest -v`)

Existing picklocal.sqlite3 from version 1 or 2 can be copied into this directory while both servers are stopped (optional; use a backup). Previously Reserved orders are migrated to Accepted on startup. The demo will otherwise create a fresh database. The role selection is a demo navigation feature, not authentication or access control.
