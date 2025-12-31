"""Test the existing Neo4j database schema."""
import os
from dotenv import load_dotenv
from backend.neo4j_adapter import Neo4jMedicalAdapter

load_dotenv()


def test_existing_schema():
    """Test queries against the existing database schema."""
    print("Testing existing Neo4j database schema...")
    
    adapter = Neo4jMedicalAdapter(
        uri=os.getenv("NEO4J_URI"),
        username=os.getenv("NEO4J_USERNAME"),
        password=os.getenv("NEO4J_PASSWORD"),
        database=os.getenv("NEO4J_DATABASE")
    )
    
    try:
        # Get database statistics
        print("\n📊 Database Statistics:")
        stats = adapter.get_database_stats()
        for label, count in sorted(stats.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"   {label}: {count} nodes")
        
        # Test medication search
        print("\n💊 Testing medication search...")
        meds = adapter.search_medications("aspirin")
        print(f"   Found {len(meds)} medications")
        for med in meds[:3]:
            print(f"   - {med.get('medication')}")
        
        # Test diagnosis search
        print("\n🏥 Testing diagnosis search...")
        diagnoses = adapter.search_diagnoses("diabetes")
        print(f"   Found {len(diagnoses)} diagnoses")
        for diag in diagnoses[:3]:
            print(f"   - {diag.get('diagnosis')}")
        
        # Test procedure search
        print("\n⚕️  Testing procedure search...")
        procedures = adapter.search_procedures("surgery")
        print(f"   Found {len(procedures)} procedures")
        for proc in procedures[:3]:
            print(f"   - {proc.get('procedure')}")
        
        # Test medical context extraction
        print("\n🔍 Testing medical context extraction...")
        
        test_queries = [
            "What medications are available for diabetes?",
            "Tell me about surgical procedures",
            "What are common diagnoses?"
        ]
        
        for query in test_queries:
            print(f"\n   Query: '{query}'")
            context = adapter.get_medical_context(query)
            if context:
                print(f"   Context found:\n{context}")
            else:
                print("   No context found")
        
        print("\n✅ All tests completed!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        adapter.close()


if __name__ == "__main__":
    test_existing_schema()
