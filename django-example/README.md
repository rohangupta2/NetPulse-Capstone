# NetPulse Django · Hands-on 8

This independent Django workspace uses its own `db.sqlite3`. The
`netpulse_django` **project** configures settings, middleware and top-level
URLs. The `devices` **app** contains the Device model, inventory queries,
views, templates, seed command and Admin configuration.

## Run locally

Use Python 3.11 or newer. Open this folder as the workspace.

On Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

From this folder, apply the included migration and validate the project:

```bash
python manage.py check
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test
```

Create your own account with `python manage.py createsuperuser`. The command
prompts for a username, optional email and password. Start the local server
with `python manage.py runserver 127.0.0.1:8085`, then sign into Admin with that
account. A local development secret is generated per process unless you set
`DJANGO_SECRET_KEY` in the environment, so a server restart may require signing
in again.

- [Overview](http://127.0.0.1:8085/) shows fleet and location counts.
- [Inventory](http://127.0.0.1:8085/devices/) searches and filters devices.
- [Django Admin](http://127.0.0.1:8085/admin/) provides Add, Change and Delete.
  The **Add Device** link on either dashboard page goes directly to the Admin
  form after sign-in.

## Demo devices

```bash
python manage.py seed_devices
python manage.py seed_devices
```

On an empty database, the first run reports `Created: 15 | Existing: 0 | Total: 15`
and the second reports `Created: 0 | Existing: 15 | Total: 15`. The demo has
5 routers, 5 switches and 5 servers across Chennai, Bengaluru, Hyderabad,
Coimbatore and Mumbai. Expect **15 total, 11 online, 4 offline and 5 locations**.
The command matches by device ID and preserves existing records with matching
IDs. Your totals include any other devices that already exist.

## ORM and MTV

Open `python manage.py shell` and try these queries:

```python
from devices.models import Device

list(Device.objects.all()[:3])
Device.objects.count()
Device.objects.filter(status=Device.Status.OFFLINE).count()
Device.objects.filter(device_type=Device.Type.ROUTER).count()
Device.objects.filter(location="Chennai").count()
Device.objects.filter(device_name__icontains="backup").count()
```

`all()` builds a SELECT, `count()` runs COUNT and `filter()` adds WHERE clauses.
In the Model-Template-View flow, a browser request goes through the URL
configuration to a view. The view queries SQLite through the model and passes
the results to a Django template. The template renders the HTML returned to
the browser. The inventory filters are GET requests and do not modify records.

## Submission evidence

The [evidence index](docs/hands-on-8/README.md) links to the Django dashboard,
Admin and inventory screenshots plus the migration, ORM, seed and test output.
