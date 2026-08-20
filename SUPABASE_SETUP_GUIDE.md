# Supabase Database Connection Guide

## Current Status
✅ Django backend is connected to **local PostgreSQL**  
⏳ Supabase connection requires **correct hostname**

## Problem
The hostname `db.ibbxiqbjkilsgerniref.supabase.co` does not exist or is invalid.

---

## 🔧 Option 1: Get Correct Supabase Details (Recommended)

### Step 1: Access Your Supabase Dashboard
1. Go to https://supabase.com/dashboard
2. Sign in to your account
3. Select your project (or create a new one)

### Step 2: Get Database Connection Details
1. Click **Settings** (gear icon in sidebar)
2. Click **Database** section
3. Scroll to **Connection info** or **Connection pooling**

### Step 3: Copy the Connection String
You should see something like:
```
postgresql://postgres.[project-ref]:[password]@aws-0-us-east-1.pooler.supabase.com:6543/postgres
```

### Step 4: Extract the Details
From the connection string, extract:
- **Host**: `aws-0-us-east-1.pooler.supabase.com` (example)
- **Port**: `6543` (for pooler) or `5432` (for direct)
- **User**: `postgres.[project-ref]` (example: `postgres.abcdefghijk`)
- **Database**: `postgres`
- **Password**: Your database password

### Step 5: Update Django Settings
Update `backend_core/config/settings.py`:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'postgres',
        'USER': 'postgres.[your-project-ref]',  # Replace with actual user
        'PASSWORD': 'Grocer@2026#DB',
        'HOST': 'aws-0-[region].pooler.supabase.com',  # Replace with actual host
        'PORT': '6543',
    }
}
```

### Step 6: Run Migrations
```bash
cd food-delivery-backend/backend_core
source ../venv/bin/activate
python3 manage.py migrate
```

---

## 🔧 Option 2: Create New Supabase Project

If you don't have a Supabase project yet:

### 1. Create Project
- Go to https://supabase.com/dashboard
- Click **New Project**
- Set project name: `grocer-pulse-db`
- Set database password: `Grocer@2026#DB`
- Choose region: US East (or closest to you)
- Click **Create new project**

### 2. Wait for Setup (2-3 minutes)
Project will initialize with PostgreSQL database

### 3. Get Connection Details
Follow Option 1, Step 2-6 above

---

## 🔧 Option 3: Stay with Local PostgreSQL

Your local database is already working. To continue using it:

### Current Configuration (Already Set)
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'grocerpulse_db',
        'USER': 'shakthi',
        'PASSWORD': '',
        'HOST': '127.0.0.1',
        'PORT': '5432',
    }
}
```

### Pros
- ✅ Already working
- ✅ No additional setup
- ✅ Free and fast
- ✅ Good for development

### Cons
- ❌ Only accessible from your Mac
- ❌ Data lost if you reinstall/reset
- ❌ Can't share database with team

---

## 📝 Common Supabase Connection Examples

### Example 1: Connection Pooler (Recommended)
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'postgres',
        'USER': 'postgres.xyzabcdefgh',
        'PASSWORD': 'your-secure-password',
        'HOST': 'aws-0-us-east-1.pooler.supabase.com',
        'PORT': '6543',
    }
}
```

### Example 2: Direct Connection
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'postgres',
        'USER': 'postgres.xyzabcdefgh',
        'PASSWORD': 'your-secure-password',
        'HOST': 'db.xyzabcdefgh.supabase.co',
        'PORT': '5432',
    }
}
```

### Example 3: Session Mode Pooler
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'postgres',
        'USER': 'postgres.xyzabcdefgh',
        'PASSWORD': 'your-secure-password',
        'HOST': 'aws-0-us-east-1.pooler.supabase.com',
        'PORT': '5432',
        'OPTIONS': {
            'sslmode': 'require',
        }
    }
}
```

---

## 🚨 Troubleshooting

### Error: "could not translate host name"
**Cause**: Invalid or incorrect hostname  
**Solution**: Double-check hostname from Supabase dashboard

### Error: "password authentication failed"
**Cause**: Wrong password  
**Solution**: Reset password in Supabase dashboard → Database settings

### Error: "connection refused"
**Cause**: Wrong port or firewall blocking  
**Solution**: 
- Use port `6543` for pooler
- Use port `5432` for direct connection
- Check firewall settings

### Error: "SSL connection required"
**Cause**: Supabase requires SSL  
**Solution**: Add SSL option:
```python
'OPTIONS': {
    'sslmode': 'require',
}
```

---

## ✅ Verification Steps

After updating configuration:

1. **Test connection**:
   ```bash
   python3 manage.py migrate
   ```

2. **Expected output**:
   ```
   Operations to perform:
     Apply all migrations: admin, auth, contenttypes, ...
   Running migrations:
     Applying contenttypes.0001_initial... OK
     Applying auth.0001_initial... OK
     ...
   ```

3. **Create superuser**:
   ```bash
   python3 manage.py createsuperuser
   ```

4. **Run development server**:
   ```bash
   python3 manage.py runserver 0.0.0.0:8000
   ```

---

## 📞 Need Help?

If you're still stuck, provide:
1. Screenshot of Supabase dashboard → Database → Connection info
2. The error message you're getting
3. Which option you chose (1, 2, or 3)

---

## 🎯 Next Steps

Choose ONE option above and follow the steps. Your Django backend will be connected and ready to use!
