#!/usr/bin/env python3
"""
Test Database Connection Script
Verifies Django database configuration without running migrations
"""

import os
import sys
import django

# Add the backend_core to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend_core'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection
from django.core.management import call_command

def test_connection():
    """Test database connection"""
    print("=" * 60)
    print("🔍 Testing Database Connection")
    print("=" * 60)
    
    try:
        # Get database settings
        db_settings = connection.settings_dict
        print(f"\n📊 Database Configuration:")
        print(f"   Engine:   {db_settings.get('ENGINE', 'Not set')}")
        print(f"   Name:     {db_settings.get('NAME', 'Not set')}")
        print(f"   User:     {db_settings.get('USER', 'Not set')}")
        print(f"   Host:     {db_settings.get('HOST', 'Not set')}")
        print(f"   Port:     {db_settings.get('PORT', 'Not set')}")
        
        # Test connection
        print(f"\n🔌 Attempting to connect...")
        cursor = connection.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        cursor.close()
        
        print(f"✅ Connection successful!")
        print(f"📦 PostgreSQL version: {version.split(',')[0]}")
        
        # Check if migrations are needed
        print(f"\n🔄 Checking migrations...")
        try:
            call_command('showmigrations', '--list')
            print(f"\n✅ All checks passed!")
            print(f"\n💡 Next steps:")
            print(f"   1. Run: python3 manage.py migrate")
            print(f"   2. Run: python3 manage.py createsuperuser")
            print(f"   3. Run: python3 manage.py runserver")
            
        except Exception as e:
            print(f"⚠️  Migrations need to be applied")
            print(f"   Run: python3 manage.py migrate")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Connection failed!")
        print(f"   Error: {str(e)}")
        print(f"\n🔧 Troubleshooting steps:")
        print(f"   1. Verify hostname is correct")
        print(f"   2. Check username and password")
        print(f"   3. Ensure port is accessible")
        print(f"   4. Check if database exists")
        print(f"\n📖 See SUPABASE_SETUP_GUIDE.md for detailed help")
        return False

if __name__ == '__main__':
    success = test_connection()
    sys.exit(0 if success else 1)
