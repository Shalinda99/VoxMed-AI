"""Neo4j adapter for existing medical database schema."""
from neo4j import GraphDatabase
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class Neo4jMedicalAdapter:
    """
    Adapter for existing Neo4j medical database.
    Works with the actual schema: Patient, Doctor, Medication, Diagnosis, etc.
    """
    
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
    
    def search_medications(self, query: str) -> List[Dict]:
        """Search for medications."""
        cypher = """
        MATCH (m:Medication)
        WHERE toLower(m.name) CONTAINS toLower($query)
        RETURN m.name as medication, m.description as description
        LIMIT 5
        """
        return self.query(cypher, {"query": query})
    
    def search_diagnoses(self, query: str) -> List[Dict]:
        """Search for diagnoses/conditions."""
        cypher = """
        MATCH (d:Diagnosis)
        WHERE toLower(d.name) CONTAINS toLower($query) 
           OR toLower(d.description) CONTAINS toLower($query)
        RETURN d.name as diagnosis, d.description as description
        LIMIT 5
        """
        return self.query(cypher, {"query": query})
    
    def search_procedures(self, query: str) -> List[Dict]:
        """Search for medical procedures."""
        cypher = """
        MATCH (p:Procedure)
        WHERE toLower(p.name) CONTAINS toLower($query)
           OR toLower(p.description) CONTAINS toLower($query)
        RETURN p.name as procedure, p.description as description
        LIMIT 5
        """
        return self.query(cypher, {"query": query})
    
    def get_drug_interactions(self, drug_name: str) -> List[Dict]:
        """Get drug interactions (if available in schema)."""
        cypher = """
        MATCH (d1:Drug)-[r]-(d2:Drug)
        WHERE toLower(d1.name) CONTAINS toLower($drug)
        RETURN d1.name as drug1, d2.name as drug2, type(r) as relationship
        LIMIT 5
        """
        return self.query(cypher, {"drug": drug_name})
    
    def get_patient_medications(self, patient_id: str = None) -> List[Dict]:
        """Get medications for a patient (example query)."""
        if patient_id:
            cypher = """
            MATCH (p:Patient {id: $patient_id})-[:HAS_PRESCRIPTION]->(pr:PrescriptionOrder)
                  -[:CONTAINS_ORDER]->(mo:MedicationOrder)-[:ORDERS]->(m:Medication)
            RETURN p.name as patient, m.name as medication, mo.dosage as dosage
            LIMIT 10
            """
            return self.query(cypher, {"patient_id": patient_id})
        else:
            # Get sample medications
            cypher = """
            MATCH (m:Medication)
            RETURN m.name as medication, m.description as description
            LIMIT 10
            """
            return self.query(cypher)
    
    def get_medical_context(self, query_text: str) -> str:
        """
        Extract relevant medical context from Neo4j based on query.
        Adapts to the existing database schema.
        """
        context_parts = []
        query_lower = query_text.lower()
        
        # Search for medications
        if any(word in query_lower for word in ['drug', 'medication', 'medicine', 'prescription']):
            meds = self.search_medications(query_text)
            if meds:
                context_parts.append("Relevant medications:")
                for m in meds[:3]:
                    desc = m.get('description', 'No description')
                    context_parts.append(f"- {m.get('medication')}: {desc}")
        
        # Search for diagnoses
        if any(word in query_lower for word in ['diagnosis', 'condition', 'disease', 'symptom']):
            diagnoses = self.search_diagnoses(query_text)
            if diagnoses:
                context_parts.append("\nRelevant diagnoses:")
                for d in diagnoses[:3]:
                    desc = d.get('description', 'No description')
                    context_parts.append(f"- {d.get('diagnosis')}: {desc}")
        
        # Search for procedures
        if any(word in query_lower for word in ['procedure', 'treatment', 'surgery', 'operation']):
            procedures = self.search_procedures(query_text)
            if procedures:
                context_parts.append("\nRelevant procedures:")
                for p in procedures[:3]:
                    desc = p.get('description', 'No description')
                    context_parts.append(f"- {p.get('procedure')}: {desc}")
        
        # If no specific keywords, do a general search
        if not context_parts:
            # Try medications first
            meds = self.search_medications(query_text)
            if meds:
                context_parts.append("Related medications:")
                for m in meds[:2]:
                    context_parts.append(f"- {m.get('medication')}")
            
            # Try diagnoses
            diagnoses = self.search_diagnoses(query_text)
            if diagnoses:
                context_parts.append("\nRelated diagnoses:")
                for d in diagnoses[:2]:
                    context_parts.append(f"- {d.get('diagnosis')}")
        
        return "\n".join(context_parts) if context_parts else ""
    
    def get_database_stats(self) -> Dict[str, int]:
        """Get statistics about the database."""
        stats = {}
        
        # Count nodes by label
        labels = self.query("CALL db.labels()")
        for label_record in labels:
            label = label_record.get('label')
            count_result = self.query(f"MATCH (n:{label}) RETURN count(n) as count")
            if count_result:
                stats[label] = count_result[0].get('count', 0)
        
        return stats
