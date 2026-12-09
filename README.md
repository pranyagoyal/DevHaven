# PickLocal v9 — Multiple simultaneous store orders

Run `python app.py` (Windows alternative: `py app.py`). Open http://localhost:8501. No pip installs. Stop any previous server with Ctrl+C first. The header shows v9.0. Hard-refresh with Ctrl+Shift+R if an old page appears.

## Demo workflow
1. Choose Customer, add products from several nearby shops, open My cart, accept the simulated fee policy and click Request all pickups. The cart groups items by store; each store gets a separate request and pickup code. Enable device alerts in My reservations if supported.
2. Open another tab at the same address, choose Shopkeeper and select that shop. Accept only when all items are ready. Pending requests expire after 10 minutes without a fee, restore stock and notify the buyer to try alternatives.
3. Both order dashboards display the same countdown based on the server clock. On-time pickup allowance = estimated travel time (ceiling of straight-line distance / 4 km/h * 60, minimum 1 minute) + 10-minute buffer. The clock starts when the seller accepts.
4. After the on-time window, a separate 20-minute late waiting countdown begins. The simulated fee is ₹1 per completed late minute, capped at ₹20. Both dashboards display remaining time and running fee. No real money is collected. Travel safely; contact the vendor if delayed.
5. Collection freezes the fee. If the late window ends before collection, the reservation expires, the stock returns to inventory, and the final simulated fee is ₹20. There is no real charge. Vendor cancellation before expiry waives fees.
6. Seller hub > Demo clock: advance by 1, 10, 15, 20, 30 or 60 minutes. The clock is shared across all tabs/devices on this server and cannot be reversed while running. Active pages poll every second; same-browser tabs also send an immediate update signal. The customer sees a live pickup banner even while browsing. Switching back to a tab triggers a refresh. Use a fresh extracted folder for a fresh demo; the demo offset resets on server restart, but saved orders do not.
7. Multiple different-product orders can be active simultaneously. Each store approves, rejects, expires, or completes its own order independently. The same product cannot be added from two different stores in one checkout. Duplicate-order prevention remains active for overlapping requests in different shops. Switching requires cancelling active pending requests; expired orders need no cancellation. Accepted orders cannot be replaced until resolved. Stock checks, cancellation of overlapping pending requests, and creation of all new store orders are atomic. If any store cannot fulfill the requested stock, no new order is created and prior requests are unchanged. Plan safe separate journeys; travel estimates are from the selected location, not a multi-stop route.

## Optional two-device demo
Default server is local-only. For a trusted private demo network and fictional data only, run `python app.py --host 0.0.0.0`. On Windows, run `ipconfig` in another terminal, locate the Wi-Fi IPv4 address, and open `http://<that-address>:8501` on the second device on the same network. Firewall or network isolation may block this; use two tabs instead. Do not expose this unauthenticated demo to the public internet. Device notifications normally require localhost or HTTPS; plain LAN HTTP may only show in-app alerts.

## Limitations
Fictional shops, shared demo customer, no authentication, simulated payments. Browser alerts require permission, supported browsers and an open page; no closed-app push. Server expiry is evaluated on API requests rather than a separate background scheduler. GPS and travel estimate are not road routing. The v4 database schema and filename are preserved, but a fresh folder is recommended for demo clock testing. Do not commit SQLite databases or personal information.

## GitHub
Replace app.py, store.py, index.html, README.md, test_store.py in the same repository directory. Keep sw.js and .gitignore. Commit changes to the existing branch. GitHub does not run the Python backend. Test with `python -m unittest -v`.
