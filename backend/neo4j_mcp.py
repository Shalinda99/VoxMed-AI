"""Neo4j MCP integration for medical knowledge base."""
from neo4j import GraphDatabase
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class Neo4jKnowledgeBase:
    """Interface to Neo4j medical knowledge base via MCP."""
    
    def __init__(self, uri: str, username: str, password: str, database: str):
        self.driver = GraphDatabase.driver(uri, auth=(username, password))
        self.database = database
        
    def close(self):
        """Close the database connection."""
        self.driver.close()
    
    def query(self, cypher: str, parameters: Dict[str, Any] = None) -> List[Dict]:
        """Execute a Cypher query and return results."""
        try:
            with self.driver.session(database=self.database) as session:
                result = session.run(cypher, parameters or {})
                return [record.data() for record in result]
        except Exception as e:
            logger.error(f"Neo4j query error: {e}")
            return []
    
    def search_symptoms(self, symptom: str) -> List[Dict]:
        """Search for medical conditions related to a symptom."""
        cypher = """
        MATCH (s:Symptom)-[:INDICATES]->(c:Condition)
        WHERE toLower(s.name) CONTAINS toLower($symptom)
        RETURN s.name as symptom, c.name as condition, c.description as description
        LIMIT 5
        """
        return self.query(cypher, {"symptom": symptom})
    
    def search_treatments(self, condition: str) -> List[Dict]:
        """Search for treatments for a medical condition."""
        cypher = """
        MATCH (c:Condition)-[:TREATED_BY]->(t:Treatment)
        WHERE toLower(c.name) CONTAINS toLower($condition)
        RETURN c.name as condition, t.name as treatment, t.description as description
        LIMIT 5
        """
        return self.query(cypher, {"condition": condition})
    
    def search_drug_interactions(self, drug: str) -> List[Dict]:
        """Search for drug interactions."""
        cypher = """
        MATCH (d1:Drug)-[i:INTERACTS_WITH]->(d2:Drug)
        WHERE toLower(d1.name) CONTAINS toLower($drug)
        RETURN d1.name as drug1, d2.name as drug2, i.severity as severity, i.description as description
        LIMIT 5
        """
        return self.query(cypher, {"drug": drug})
    
    def get_medical_context(self, query_text: str) -> str:
        """
        Extract relevant medical context from Neo4j based on query.
        This is a simple keyword-based approach.
        """
        context_parts = []
        
        # Search for symptoms
        symptoms = self.search_symptoms(query_text)
        if symptoms:
            context_parts.append("Relevant symptoms and conditions:")
            for s in symptoms:
                context_parts.append(f"- {s.get('symptom')}: {s.get('condition')}")
        
        # Search for treatments
        treatments = self.search_treatments(query_text)
        if treatments:
            context_parts.append("\nRelevant treatments:")
            for t in treatments:
                context_parts.append(f"- {t.get('treatment')} for {t.get('condition')}")
        
        # Search for drug interactions
        drugs = self.search_drug_interactions(query_text)
        if drugs:
            context_parts.append("\nDrug interactions:")
            for d in drugs:
                context_parts.append(f"- {d.get('drug1')} + {d.get('drug2')}: {d.get('severity')}")
        
        return "\n".join(context_parts) if context_parts else ""
