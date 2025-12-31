"""Populate Neo4j with sample medical knowledge."""
import os
from dotenv import load_dotenv
from backend.neo4j_mcp import Neo4jKnowledgeBase

load_dotenv()


def populate_sample_data():
    """Add sample medical data to Neo4j."""
    print("Populating Neo4j with sample medical data...")
    
    kb = Neo4jKnowledgeBase(
        uri=os.getenv("NEO4J_URI"),
        username=os.getenv("NEO4J_USERNAME"),
        password=os.getenv("NEO4J_PASSWORD"),
        database=os.getenv("NEO4J_DATABASE")
    )
    
    try:
        # Clear existing data (optional - comment out if you want to keep existing data)
        print("Clearing existing data...")
        kb.query("MATCH (n) DETACH DELETE n")
        
        # Create Symptoms
        print("Creating symptoms...")
        symptoms = [
            {"name": "Headache", "description": "Pain in the head or upper neck"},
            {"name": "Fever", "description": "Elevated body temperature above normal"},
            {"name": "Cough", "description": "Sudden expulsion of air from the lungs"},
            {"name": "Fatigue", "description": "Extreme tiredness or exhaustion"},
            {"name": "Nausea", "description": "Feeling of sickness with urge to vomit"},
            {"name": "Chest Pain", "description": "Discomfort or pain in the chest area"},
            {"name": "Shortness of Breath", "description": "Difficulty breathing or breathlessness"}
        ]
        
        for symptom in symptoms:
            kb.query(
                "CREATE (s:Symptom {name: $name, description: $description})",
                symptom
            )
        
        # Create Conditions
        print("Creating conditions...")
        conditions = [
            {"name": "Migraine", "description": "Severe recurring headache", "severity": "moderate"},
            {"name": "Common Cold", "description": "Viral infection of upper respiratory tract", "severity": "mild"},
            {"name": "Influenza", "description": "Viral infection causing fever and body aches", "severity": "moderate"},
            {"name": "Hypertension", "description": "High blood pressure", "severity": "moderate"},
            {"name": "Diabetes Type 2", "description": "Metabolic disorder affecting blood sugar", "severity": "serious"},
            {"name": "Asthma", "description": "Chronic respiratory condition", "severity": "moderate"},
            {"name": "Pneumonia", "description": "Lung infection causing inflammation", "severity": "serious"}
        ]
        
        for condition in conditions:
            kb.query(
                "CREATE (c:Condition {name: $name, description: $description, severity: $severity})",
                condition
            )
        
        # Create Treatments
        print("Creating treatments...")
        treatments = [
            {"name": "Ibuprofen", "description": "Pain reliever and anti-inflammatory", "dosage": "200-400mg every 4-6 hours"},
            {"name": "Acetaminophen", "description": "Pain reliever and fever reducer", "dosage": "500-1000mg every 4-6 hours"},
            {"name": "Rest and Hydration", "description": "Adequate rest and fluid intake", "dosage": "As needed"},
            {"name": "Antiviral Medication", "description": "Medication to treat viral infections", "dosage": "As prescribed"},
            {"name": "Blood Pressure Medication", "description": "Medication to control hypertension", "dosage": "As prescribed"},
            {"name": "Insulin Therapy", "description": "Hormone therapy for diabetes", "dosage": "As prescribed"},
            {"name": "Bronchodilator", "description": "Medication to open airways", "dosage": "As needed"},
            {"name": "Antibiotics", "description": "Medication to treat bacterial infections", "dosage": "As prescribed"}
        ]
        
        for treatment in treatments:
            kb.query(
                "CREATE (t:Treatment {name: $name, description: $description, dosage: $dosage})",
                treatment
            )
        
        # Create Drugs
        print("Creating drugs...")
        drugs = [
            {"name": "Aspirin", "description": "Blood thinner and pain reliever"},
            {"name": "Warfarin", "description": "Anticoagulant medication"},
            {"name": "Metformin", "description": "Diabetes medication"},
            {"name": "Lisinopril", "description": "ACE inhibitor for blood pressure"},
            {"name": "Albuterol", "description": "Bronchodilator for asthma"}
        ]
        
        for drug in drugs:
            kb.query(
                "CREATE (d:Drug {name: $name, description: $description})",
                drug
            )
        
        # Create Relationships: Symptoms → Conditions
        print("Creating symptom-condition relationships...")
        symptom_conditions = [
            ("Headache", "Migraine"),
            ("Headache", "Hypertension"),
            ("Fever", "Common Cold"),
            ("Fever", "Influenza"),
            ("Fever", "Pneumonia"),
            ("Cough", "Common Cold"),
            ("Cough", "Pneumonia"),
            ("Cough", "Asthma"),
            ("Fatigue", "Influenza"),
            ("Fatigue", "Diabetes Type 2"),
            ("Nausea", "Migraine"),
            ("Chest Pain", "Hypertension"),
            ("Shortness of Breath", "Asthma"),
            ("Shortness of Breath", "Pneumonia")
        ]
        
        for symptom, condition in symptom_conditions:
            kb.query("""
                MATCH (s:Symptom {name: $symptom})
                MATCH (c:Condition {name: $condition})
                CREATE (s)-[:INDICATES]->(c)
            """, {"symptom": symptom, "condition": condition})
        
        # Create Relationships: Conditions → Treatments
        print("Creating condition-treatment relationships...")
        condition_treatments = [
            ("Migraine", "Ibuprofen"),
            ("Migraine", "Rest and Hydration"),
            ("Common Cold", "Rest and Hydration"),
            ("Common Cold", "Acetaminophen"),
            ("Influenza", "Antiviral Medication"),
            ("Influenza", "Rest and Hydration"),
            ("Hypertension", "Blood Pressure Medication"),
            ("Diabetes Type 2", "Insulin Therapy"),
            ("Asthma", "Bronchodilator"),
            ("Pneumonia", "Antibiotics"),
            ("Pneumonia", "Rest and Hydration")
        ]
        
        for condition, treatment in condition_treatments:
            kb.query("""
                MATCH (c:Condition {name: $condition})
                MATCH (t:Treatment {name: $treatment})
                CREATE (c)-[:TREATED_BY]->(t)
            """, {"condition": condition, "treatment": treatment})
        
        # Create Drug Interactions
        print("Creating drug interactions...")
        interactions = [
            ("Aspirin", "Warfarin", "major", "Increased bleeding risk"),
            ("Metformin", "Lisinopril", "moderate", "May affect kidney function"),
            ("Aspirin", "Ibuprofen", "moderate", "Reduced effectiveness of aspirin")
        ]
        
        for drug1, drug2, severity, description in interactions:
            kb.query("""
                MATCH (d1:Drug {name: $drug1})
                MATCH (d2:Drug {name: $drug2})
                CREATE (d1)-[:INTERACTS_WITH {severity: $severity, description: $description}]->(d2)
            """, {"drug1": drug1, "drug2": drug2, "severity": severity, "description": description})
        
        # Verify data
        print("\nVerifying data...")
        symptom_count = kb.query("MATCH (s:Symptom) RETURN count(s) as count")[0]['count']
        condition_count = kb.query("MATCH (c:Condition) RETURN count(c) as count")[0]['count']
        treatment_count = kb.query("MATCH (t:Treatment) RETURN count(t) as count")[0]['count']
        drug_count = kb.query("MATCH (d:Drug) RETURN count(d) as count")[0]['count']
        
        print(f"✓ Created {symptom_count} symptoms")
        print(f"✓ Created {condition_count} conditions")
        print(f"✓ Created {treatment_count} treatments")
        print(f"✓ Created {drug_count} drugs")
        
        # Test queries
        print("\nTesting sample queries...")
        
        # Test 1: Find conditions for headache
        results = kb.search_symptoms("headache")
        print(f"\n1. Conditions related to 'headache': {len(results)} found")
        for r in results:
            print(f"   - {r.get('symptom')} → {r.get('condition')}")
        
        # Test 2: Find treatments for migraine
        results = kb.search_treatments("migraine")
        print(f"\n2. Treatments for 'migraine': {len(results)} found")
        for r in results:
            print(f"   - {r.get('treatment')}: {r.get('description')}")
        
        # Test 3: Find drug interactions
        results = kb.search_drug_interactions("aspirin")
        print(f"\n3. Drug interactions with 'aspirin': {len(results)} found")
        for r in results:
            print(f"   - {r.get('drug1')} + {r.get('drug2')}: {r.get('severity')}")
        
        print("\n✅ Sample data populated successfully!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        kb.close()


if __name__ == "__main__":
    populate_sample_data()
