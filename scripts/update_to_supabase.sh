#!/bin/bash
#
# Interactive Supabase Database Configuration Script
# This script helps you update Django settings to connect to Supabase
#

set -e

SETTINGS_FILE="../backend_core/config/settings.py"
BACKUP_FILE="../backend_core/config/settings.py.backup"

echo "============================================================"
echo "🚀 Supabase Database Configuration Wizard"
echo "============================================================"
echo ""

# Function to prompt for input
prompt_input() {
    local prompt="$1"
    local default="$2"
    local value
    
    if [ -n "$default" ]; then
        read -p "$prompt [$default]: " value
        echo "${value:-$default}"
    else
        read -p "$prompt: " value
        echo "$value"
    fi
}

# Check if settings file exists
if [ ! -f "$SETTINGS_FILE" ]; then
    echo "❌ Error: settings.py not found at $SETTINGS_FILE"
    exit 1
fi

echo "📋 Please provide your Supabase connection details."
echo "   (Get these from: https://supabase.com/dashboard → Settings → Database)"
echo ""

# Get connection details
echo "1️⃣  Database Host"
echo "   Examples:"
echo "   - aws-0-us-east-1.pooler.supabase.com (Connection Pooler)"
echo "   - db.xyzabcdefgh.supabase.co (Direct Connection)"
DB_HOST=$(prompt_input "Enter Host")

if [ -z "$DB_HOST" ]; then
    echo "❌ Host is required!"
    exit 1
fi

echo ""
echo "2️⃣  Database Port"
DB_PORT=$(prompt_input "Enter Port" "6543")

echo ""
echo "3️⃣  Database Name"
DB_NAME=$(prompt_input "Enter Database Name" "postgres")

echo ""
echo "4️⃣  Database User"
echo "   Example: postgres.xyzabcdefgh"
DB_USER=$(prompt_input "Enter User")

if [ -z "$DB_USER" ]; then
    echo "❌ User is required!"
    exit 1
fi

echo ""
echo "5️⃣  Database Password"
DB_PASSWORD=$(prompt_input "Enter Password" "Grocer@2026#DB")

if [ -z "$DB_PASSWORD" ]; then
    echo "❌ Password is required!"
    exit 1
fi

echo ""
echo "============================================================"
echo "📝 Configuration Summary"
echo "============================================================"
echo "Host:     $DB_HOST"
echo "Port:     $DB_PORT"
echo "Database: $DB_NAME"
echo "User:     $DB_USER"
echo "Password: ********"
echo ""

read -p "❓ Is this correct? (yes/no): " CONFIRM

if [ "$CONFIRM" != "yes" ] && [ "$CONFIRM" != "y" ]; then
    echo "❌ Cancelled. No changes made."
    exit 0
fi

echo ""
echo "💾 Creating backup of current settings..."
cp "$SETTINGS_FILE" "$BACKUP_FILE"
echo "✅ Backup created: $BACKUP_FILE"

echo ""
echo "🔧 Updating database configuration..."

# Create the new database configuration
NEW_DB_CONFIG="# --- DATABASE ---
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': '$DB_NAME',
        'USER': '$DB_USER',
        'PASSWORD': '$DB_PASSWORD',
        'HOST': '$DB_HOST',
        'PORT': '$DB_PORT',
    }
}"

# Update the settings file
# Note: This is a simple replacement. For production, use more robust parsing
python3 << END
import re

with open('$SETTINGS_FILE', 'r') as f:
    content = f.read()

# Find and replace the DATABASES configuration
pattern = r'# --- DATABASE ---.*?^}'
replacement = '''$NEW_DB_CONFIG'''

new_content = re.sub(pattern, replacement, content, flags=re.MULTILINE | re.DOTALL)

with open('$SETTINGS_FILE', 'w') as f:
    f.write(new_content)

print("✅ Configuration updated successfully!")
END

echo ""
echo "🧪 Testing connection..."
cd ../backend_core

if source ../../venv/bin/activate && python3 manage.py check --database default 2>&1 | grep -q "System check identified no issues"; then
    echo "✅ Database connection test passed!"
    echo ""
    echo "🎉 Success! Your Django backend is now connected to Supabase!"
    echo ""
    echo "📝 Next steps:"
    echo "   1. Run migrations: python3 manage.py migrate"
    echo "   2. Create superuser: python3 manage.py createsuperuser"
    echo "   3. Start server: python3 manage.py runserver 0.0.0.0:8000"
    echo ""
    echo "📄 Backup saved at: $BACKUP_FILE"
else
    echo "❌ Connection test failed!"
    echo ""
    echo "🔄 Restoring backup..."
    cp "$BACKUP_FILE" "$SETTINGS_FILE"
    echo "✅ Backup restored"
    echo ""
    echo "💡 Troubleshooting:"
    echo "   1. Verify hostname is correct"
    echo "   2. Check username format (should be postgres.xxxxx)"
    echo "   3. Verify password is correct"
    echo "   4. Try different port (6543 for pooler, 5432 for direct)"
    echo ""
    echo "📖 See SUPABASE_SETUP_GUIDE.md for detailed help"
    exit 1
fi
