# EcoCycle

EcoCycle supports user recycling pickups, approved recycler collections, and a separate reuse marketplace for pre-owned electronics.

## Run locally on Windows

1. Open this project folder in VS Code.
2. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install packages and prepare the database:
   ```powershell
   python -m pip install -r requirements.txt
   python manage.py migrate
   python manage.py createsuperuser
   ```
4. Start the site at `http://127.0.0.1:8000/`:
   ```powershell
   python manage.py runserver
   ```

## Deploy online with Render

The root `render.yaml` defines a free Django web service and free PostgreSQL database. `build.sh` installs dependencies, collects static files, and applies migrations. Render generates the production `SECRET_KEY`; it is not stored in this repository.

1. Create a private GitHub repository and upload this project source. Do not upload `db.sqlite3`, `media/`, `private_uploads/`, `.venv/`, or `.env`.
2. In Render, choose **New → Blueprint**, connect the repository, and review the resources and price before applying. Render asks for `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD`; enter the email and a strong password you choose. The build creates the admin account once, and subsequent deploys leave it unchanged.

This free demo may sleep after 15 minutes without traffic, and its local filesystem is temporary: uploaded photos and private recycler files can disappear after a restart/redeploy. The free Postgres database expires after 30 days. Keep backups and do not use this setup for important or real customer data. Upgrade to paid hosting and persistent storage before using it as a production service. See [Render's free-plan limits](https://render.com/docs/free).

## Login roles

Use the same `/login/` page and choose User, Recycler, or Admin. The account must have the selected role. The initial admin account is set during Render setup using the private bootstrap values above; the admin role opens `/admin/`.

The distributable ZIP omits the local database, uploaded media, and private recycler verification documents. On a fresh extraction, migrate the database and create a superuser as shown above; then register user and recycler accounts again.

Recycler applicants use **Apply to join** on the login page. The application asks for organization/contact details, service area, PAN proof, CPCB recycler registration, CTO, and applicable SPCB authorization. Documents are stored privately. Admin reviews them from **Recycler profiles** in `/admin/` and approves complete applications. Approval on this project is a platform review and does not replace official CPCB/SPCB registration.

After approval, recyclers use the same login page and choose **Recycler**. They can see open pickups from every location and a network-wide status board. Full address and phone remain hidden until a recycler accepts a pickup. The user and the assigned recycler then share a private pickup chat and direct contact details. The recycler updates progress; the user tracks it in **My Pickups**.

## Marketplace orders

- Users can list reusable devices or request a device from another user.
- After the seller accepts, the buyer and seller use the private order page to chat and agree on handover.
- Seller marks the item handed over; buyer confirms receipt to complete the order.
- Payment is arranged directly between buyer and seller. EcoCycle records the request and its status; it does not process payments.

Run `python manage.py migrate` after extracting the project to apply any pending database changes.
