# Quick Start Guide

## What Changed?

Your Django settings have been updated for better security. All sensitive credentials are now in environment variables.

## Getting Started

### 1. Environment Setup (Already Done)
The `.env` file has been created with your current development credentials.

### 2. Install Dependencies
```bash
cd /Users/shakthi/Documents/FDAPP/food-delivery-backend
pip install -r requirements.txt
```

### 3. Run the Server
```bash
cd backend_core
python manage.py runserver
```

## Files Created/Modified

### Created:
- `.env` - Your environment variables (DO NOT commit to git!)
- `.env.example` - Template for team members
- `.gitignore` - Excludes sensitive files
- `SECURITY_FIXES.md` - Detailed security documentation
- `QUICK_START.md` - This file

### Modified:
- `backend_core/config/settings.py` - Now uses environment variables

## Important Notes

### For Development:
✅ Everything is ready to use  
✅ Your existing credentials are preserved in `.env`  
✅ No changes needed to run the application

### For Production:
⚠️ Generate a new `DJANGO_SECRET_KEY`  
⚠️ Set `DEBUG=False` in `.env`  
⚠️ Update `ALLOWED_HOSTS` with your domain  
⚠️ Use production API keys

## Environment Variables Reference

Your `.env` file contains:
- Django configuration (SECRET_KEY, DEBUG, ALLOWED_HOSTS)
- Database credentials (PostgreSQL/Supabase)
- Cloudinary credentials (for image uploads)
- Razorpay credentials (for payments)
- CORS settings (for frontend access)

## Troubleshooting

### "Module not found: dotenv"
```bash
pip install python-dotenv
```

### "Database connection error"
Check your PostgreSQL is running:
```bash
psql -U shakthi -d grocerpulse_db
```

### "CORS error from frontend"
Add your frontend URL to `CORS_ALLOWED_ORIGINS` in `.env`:
```
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173
```

## Next Steps

1. ✅ Settings are secure and working
2. Run migrations: `python manage.py migrate`
3. Create superuser: `python manage.py createsuperuser`
4. Start development: `python manage.py runserver`

## Need Help?

- Security documentation: See `SECURITY_FIXES.md`
- Django security checklist: https://docs.djangoproject.com/en/stable/howto/deployment/checklist/
- Environment variables: Edit `.env` file
