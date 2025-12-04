"""Test direct import"""

import sys
print("Python path:", sys.path[0])

try:
    print("\n1. Testing database.supabase_client import...")
    from database import supabase_client
    print(f"   Module: {supabase_client}")
    print(f"   Dir: {dir(supabase_client)}")
    
    print("\n2. Testing SupabaseClient class...")
    from database.supabase_client import SupabaseClient
    print(f"   ✅ SupabaseClient imported: {SupabaseClient}")
    
    print("\n3. Testing db_client instance...")
    from database.supabase_client import db_client
    print(f"   ✅ db_client imported: {db_client}")
    print(f"   Type: {type(db_client)}")
    
    print("\n✅ All imports successful!")
    
except ImportError as e:
    print(f"\n❌ Import Error: {e}")
    import traceback
    traceback.print_exc()
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()