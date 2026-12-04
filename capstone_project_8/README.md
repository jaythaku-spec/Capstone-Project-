# NetPulse Hands-on 8

This standalone Django project uses Django Admin for device management and Django templates for the overview and inventory. The `netpulse_django` project contains the settings and root URL configuration. The `devices` app contains the model, views, templates, Admin setup, and seed command.

## Set up the app

Run from `capstone_project_8`. The project uses Django 5.2 LTS and was verified with Python 3.14.8 and Django 5.2.20. [Django Python compatibility](https://docs.djangoproject.com/en/5.2/releases/5.2/#python-compatibility)

Create and activate the virtual environment on macOS or Linux.

```sh
python3 -m venv .venv
source .venv/bin/activate
```

Use these commands in Windows PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies, migrate, seed, and start the app from the active environment.

```sh
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_devices
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

Answer `createsuperuser` interactively with your own username and password. The dashboard’s **Add device** link opens the real Django Admin form. Django prompts for login first if you have no admin session. The development settings generate a secret key for each process unless `DJANGO_SECRET_KEY` is supplied in the environment. A server restart can require another sign-in. [Overview](http://127.0.0.1:8085/) · [Inventory](http://127.0.0.1:8085/devices/) · [Django Admin](http://127.0.0.1:8085/admin/)

## Database and migrations

The app stores records in `db.sqlite3` in this project. `devices/migrations/0001_initial.py` creates the `Device` table. `device_id` is unique, the IP address uses Django's `GenericIPAddressField`, and new devices default to online. Django Admin supports adding, changing, and deleting devices, search by ID, name, or IP, and filters by status and device type. [Django Admin documentation](https://docs.djangoproject.com/en/5.2/ref/contrib/admin/)

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test
```

## Seed and query the inventory

`python manage.py seed_devices` inserts five routers, five switches, and five servers across Chennai, Bengaluru, Hyderabad, Coimbatore, and Mumbai. On a fresh database it creates **15** devices. Repeat it to confirm it creates **0** and skips **15** existing IDs. The ORM uses `get_or_create` keyed by `device_id`, so it preserves learner records. The workspace copy already has the 15 demo devices. Run the migration and seed steps above when setting up a fresh checkout. [Django queryset documentation](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#get-or-create)

Run these queries in `python manage.py shell`.

```python
from devices.models import Device

Device.objects.all()
Device.objects.count()
Device.objects.filter(status=Device.Status.OFFLINE)
Device.objects.filter(device_type=Device.Type.ROUTER)
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="Chennai")
```

The ORM turns `.all()` into a `SELECT`, `.count()` into an aggregate `COUNT`, and `.filter()` into parameterized `WHERE` conditions. On the fresh demo inventory, these calls find 15 devices, four offline devices, five routers, and three Chennai devices.

## How the pages work

A browser GET reaches a URL route and its view. The view validates query parameters, queries the `Device` model in SQLite through the ORM, and renders a template that extends `base.html`. The overview uses conditional counts for online and offline devices and a distinct count for locations. The inventory combines a case-insensitive search across name, ID, IP address, and location with device-type and status filters. **Clear filters** returns to the unfiltered list. [Django request and response tutorial](https://docs.djangoproject.com/en/5.2/intro/tutorial03/)

## Submission evidence

The walkthrough captured the empty dashboard, the seeded **15 total / 11 online / 4 offline / 5 locations** dashboard, public filters, and Admin CRUD with a disposable verification account. It also recorded both seed runs, migrations, ORM shell results, and the test output. [Verification results](result/README.md)
