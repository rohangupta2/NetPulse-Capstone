# Hands-on 8 evidence

## Browser screenshots

- [Empty dashboard](01-empty-dashboard.png) before seeding, with all counters at zero.
- [Seeded dashboard](02-django-dashboard.png) with 15 devices, 11 online, 4 offline and 5 locations.
- [Django Admin device list](03-admin-devices.png) with search, filters and the deletion confirmation.
- [Admin Add Device form](04-admin-add-device.png) with sample device details.
- [Admin Change Device form](05-admin-change-delete.png) with editable fields and the Delete control.
- [Filtered inventory](06-inventory-search-filters.png) showing one offline server in Mumbai.
- [Admin save confirmation](09-admin-save-success.png) showing the added device in the list.

## Command output

- [Migrations](migrations.txt) show the schema applied to the new SQLite database.
- [Seed runs](seed-runs.txt) show that the second run added zero devices. [Screenshot](07-seed-runs.png)
- [ORM output](orm-demo.txt) shows the sample queries and the counts from SQLite.
- [Django tests](django-tests.txt) show 15 passing tests. [Screenshot](08-django-tests.png)
- [Browser verification](browser-verification.txt) records the Admin and inventory checks, including the mobile layout.
- [Side-by-side run](side-by-side.txt) verifies that FastAPI and Django can run together on separate ports and SQLite databases.
