"""Test Neo4j connection and MCP integration."""
import os
from dotenv import load_dotenv
from backend.neo4j_mcp import Neo4jKnowledgeBase

load_dotenv()


def test_connection():
    """Test basic Neo4j connection."""
    print("Testing Neo4j connection...")
    
    kb = Neo4jKnowledgeBase(
        uri=os.getenv("NEO4J_URI"),
        username=os.getenv("NEO4J_USERNAME"),
        password=os.getenv("NEO4J_PASSWORD"),
        database=os.getenv("NEO4J_DATABASE")
    )
    
    try:
        # Test basic query
        result = kb.query("RETURN 1 as test")
        print(f"✓ Connection successful: {result}")
        
        # Test node labels
        labels = kb.query("CALL db.labels()")
        print(f"✓ Available labels: {[r['label'] for r in labels]}")
        
        # Test relationship types
        rels = kb.query("CALL db.relationshipTypes()")
        print(f"✓ Available relationships: {[r['relationshipType'] for r in rels]}")
        
        # Test medical context extraction
        context = kb.get_medical_context("headache symptoms")
        print(f"✓ Medical context: {context if context else 'No data found'}")
        
        print("\n✅ All tests passed!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    
    finally:
        kb.close()


if __name__ == "__main__":
    test_connection()
