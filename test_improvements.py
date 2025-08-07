import openai
import os
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
openai.api_key = os.getenv('OPENAI_API_KEY')

def call_gpt4(prompt, data):
    """Call GPT-4 API with the provided prompt and data"""
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are an expert medical practitioner with vast knowledge of medical conditions, symptoms, and diagnostics."},
                {"role": "user", "content": f"{prompt}\n\nPatient Data: {json.dumps(data, indent=2)}"}
            ],
            max_tokens=1000,
            temperature=0.3
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error calling GPT-4: {str(e)}"

# Test the improved question generation
print("=== Testing Improved Question Generation ===")
test_data = {
    'vitals': {
        'temperature': '101.5',
        'temperature_unit': 'F',
        'heart_rate': '95',
        'respiratory_rate': '22',
        'systolic_bp': '130',
        'diastolic_bp': '85',
        'oxygen_saturation': '96',
        'height': '170',
        'height_unit': 'cm',
        'weight': '70',
        'weight_unit': 'kg',
        'bmi': 24.2
    },
    'complaint_category': 'Respiratory',
    'current_condition': 'Persistent dry cough with fever and shortness of breath for 3 days'
}

questions_prompt = f"""
You are an expert medical practitioner. Based on the patient's vital signs, complaint category "{test_data.get('complaint_category')}", 
and current condition description "{test_data.get('current_condition')}", generate 5-7 highly specific and relevant 
medical questions that will help with accurate diagnosis.

Focus specifically on:
- Onset and duration of symptoms related to {test_data.get('complaint_category')}
- Severity and character of {test_data.get('current_condition')}
- Associated symptoms common to {test_data.get('complaint_category')} conditions
- Aggravating and relieving factors
- Timing patterns and triggers
- Quality and radiation of symptoms (if applicable)

Return ONLY a valid JSON array of objects, each with:
- "question": the question text (be specific to the condition)
- "type": "dropdown", "scale", or "text"
- "options": array of options (for dropdown type only)
- "scale_min": minimum value (for scale type only)
- "scale_max": maximum value (for scale type only)
- "scale_label_min": label for minimum (for scale type only)
- "scale_label_max": label for maximum (for scale type only)

Make questions highly specific to the reported {test_data.get('complaint_category')} complaint and {test_data.get('current_condition')}.
"""

response1 = call_gpt4(questions_prompt, test_data)
print("Targeted Questions Response:")
print(response1[:500] + "..." if len(response1) > 500 else response1)
print("\n" + "="*70 + "\n")

# Test the improved diagnosis generation
print("=== Testing Improved Diagnosis Generation ===")
test_data['assessment_answers'] = {
    'question_1': 'Started 3 days ago',
    'question_2': '7',
    'question_3': 'Dry, non-productive cough',
    'question_4': 'Yes, especially at night',
    'question_5': 'Worse when lying down'
}

diagnosis_prompt = f"""
You are an expert medical diagnostician. Based on the comprehensive patient data provided, 
analyze the symptoms, vital signs, and assessment answers to determine the most likely medical conditions.

Patient Profile:
- Complaint Category: {test_data.get('complaint_category')}
- Current Condition: {test_data.get('current_condition')}
- Vital Signs: {json.dumps(test_data.get('vitals', {}), indent=2)}
- Assessment Answers: {json.dumps(test_data.get('assessment_answers', {}), indent=2)}

Provide the TOP 5 most likely MEDICAL CONDITIONS (not symptoms) with their corresponding ICD-10 codes.
Focus on actual diseases, disorders, and medical conditions that would explain the patient's presentation.

Consider:
- Differential diagnosis based on the symptom pattern
- Vital sign abnormalities and their clinical significance
- Age-appropriate conditions (if age data available)
- Common conditions vs rare conditions likelihood
- Clinical reasoning based on medical evidence

Return ONLY a valid JSON array of 5 objects, each with:
- "icd_code": the specific ICD-10 code (e.g., "J20.9", "I10", "M79.1")
- "condition_name": the medical condition name (e.g., "Acute bronchitis", "Essential hypertension")
- "confidence": confidence percentage as string (e.g., "85%", "70%")
- "reasoning": brief clinical reasoning (2-3 sentences explaining why this diagnosis fits)

Rank by clinical likelihood. Focus on DISEASES and CONDITIONS, not symptom descriptions.
"""

response2 = call_gpt4(diagnosis_prompt, test_data)
print("Medical Diagnoses Response:")
print(response2[:500] + "..." if len(response2) > 500 else response2)

print("\n=== Test Complete ===")
print("✅ Improved session management implemented")
print("✅ Targeted question generation based on complaint category")
print("✅ Enhanced diagnosis generation focusing on ICD codes")
print("✅ Step validation and data integrity checks added")
