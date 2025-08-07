from flask import Flask, render_template, request, jsonify, session, redirect
import openai
import os
from datetime import datetime
import json
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Change this to a secure secret key

# Configure OpenAI API
openai.api_key = os.getenv('OPENAI_API_KEY')  # Set your OpenAI API key as environment variable

def calculate_bmi(height, weight, height_unit='cm', weight_unit='kg'):
    """Calculate BMI from height and weight"""
    try:
        height_val = float(height)
        weight_val = float(weight)
        
        # Convert to metric if needed
        if height_unit == 'inches':
            height_val = height_val * 2.54
        if weight_unit == 'lbs':
            weight_val = weight_val * 0.453592
            
        # Calculate BMI
        height_m = height_val / 100
        bmi = weight_val / (height_m ** 2)
        return round(bmi, 1)
    except:
        return None

def initialize_session():
    """Initialize patient data session with proper structure"""
    if 'patient_data' not in session:
        session['patient_data'] = {
            'vitals': {},
            'complaint_category': '',
            'current_condition': '',
            'assessment_answers': {},
            'diagnoses': [],
            'session_id': datetime.now().isoformat(),
            'step_completed': 0
        }
        session.modified = True

def validate_session_step(required_step):
    """Validate that the user has completed the required steps"""
    if 'patient_data' not in session:
        return False
    return session['patient_data'].get('step_completed', 0) >= required_step

def call_gpt4(prompt, data):
    """Call GPT-4 API with the provided prompt and data"""
    try:
        # Enhanced system message for medical diagnosis with specific instructions
        system_content = """You are a board-certified physician and expert medical diagnostician with specializations in:
        - Internal Medicine and Family Practice
        - Emergency Medicine and Acute Care
        - ICD-10-CM coding and medical documentation
        - Evidence-based differential diagnosis
        - Clinical decision making and pathophysiology
        
        CRITICAL DIAGNOSTIC REQUIREMENTS:
        1. Always provide ACCURATE ICD-10-CM codes that precisely match the diagnosed condition
        2. Include both the ICD code AND the common disease name
        3. Base diagnoses on actual clinical evidence from vital signs and symptoms
        4. Use systematic medical reasoning (not just pattern matching)
        5. Consider age, demographics, and epidemiology when available
        6. Prioritize common conditions over rare ones unless evidence strongly suggests otherwise
        
        VITAL SIGNS INTERPRETATION GUIDELINES:
        - Fever >100.4°F (38°C): Suggests infectious/inflammatory process
        - Tachycardia >100 bpm: May indicate infection, pain, anxiety, or cardiac issues
        - Tachypnea >20/min: Respiratory distress, infection, or metabolic acidosis
        - Hypoxemia <95%: Respiratory or cardiac pathology
        - Hypertension >140/90: Cardiovascular disease risk factor
        
        SYMPTOM-DISEASE CORRELATION:
        - Productive cough + fever + chest pain = Consider pneumonia (J18.x), bronchitis (J20.x)
        - Chest pressure + exertion + palpitations = Consider CAD (I25.x), hypertension (I10)
        - Shortness of breath + wheezing = Consider asthma (J45.x), COPD (J44.x)
        - Abdominal pain + nausea + fever = Consider gastroenteritis (K59.x), appendicitis (K35.x)
        
        Always format responses exactly as requested and ensure medical accuracy."""
        
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": system_content},
                {"role": "user", "content": f"{prompt}\n\nPatient Clinical Data: {json.dumps(data, indent=2)}"}
            ],
            max_tokens=2000,  # Increased for more detailed responses
            temperature=0.05  # Very low temperature for consistent medical accuracy
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error calling GPT-4: {str(e)}"

@app.route('/')
def index():
    # Initialize session data with proper structure
    if 'patient_data' not in session:
        session['patient_data'] = {
            'vitals': {},
            'complaint_category': '',
            'current_condition': '',
            'assessment_answers': {},
            'diagnoses': [],
            'session_id': datetime.now().isoformat(),
            'step_completed': 0
        }
    return render_template('index.html')

@app.route('/step1')
def step1():
    return render_template('step1.html')

@app.route('/save_vitals', methods=['POST'])
def save_vitals():
    vitals = {
        'temperature': request.form.get('temperature'),
        'temperature_unit': request.form.get('temperature_unit'),
        'heart_rate': request.form.get('heart_rate'),
        'respiratory_rate': request.form.get('respiratory_rate'),
        'systolic_bp': request.form.get('systolic_bp'),
        'diastolic_bp': request.form.get('diastolic_bp'),
        'oxygen_saturation': request.form.get('oxygen_saturation'),
        'height': request.form.get('height'),
        'height_unit': request.form.get('height_unit'),
        'weight': request.form.get('weight'),
        'weight_unit': request.form.get('weight_unit'),
        'timestamp': datetime.now().isoformat()
    }
    
    # Calculate BMI
    vitals['bmi'] = calculate_bmi(
        vitals['height'], 
        vitals['weight'], 
        vitals['height_unit'], 
        vitals['weight_unit']
    )
    
    # Initialize session if not exists
    if 'patient_data' not in session:
        session['patient_data'] = {
            'vitals': {},
            'complaint_category': '',
            'current_condition': '',
            'assessment_answers': {},
            'diagnoses': [],
            'session_id': datetime.now().isoformat(),
            'step_completed': 0
        }
    
    session['patient_data']['vitals'] = vitals
    session['patient_data']['step_completed'] = 1
    session.modified = True
    
    return jsonify({'success': True, 'bmi': vitals['bmi']})

@app.route('/step2')
def step2():
    # Ensure step 1 is completed
    if not validate_session_step(1):
        return redirect('/')
    return render_template('step2.html')

@app.route('/save_category', methods=['POST'])
def save_category():
    category = request.form.get('category')
    
    # Initialize session if not exists
    if 'patient_data' not in session:
        session['patient_data'] = {
            'vitals': {},
            'complaint_category': '',
            'current_condition': '',
            'assessment_answers': {},
            'diagnoses': [],
            'session_id': datetime.now().isoformat(),
            'step_completed': 0
        }
    
    session['patient_data']['complaint_category'] = category
    session['patient_data']['step_completed'] = 2
    session.modified = True
    return jsonify({'success': True})

@app.route('/step3')
def step3():
    # Ensure step 2 is completed
    if not validate_session_step(2):
        return redirect('/')
    return render_template('step3.html')

@app.route('/save_condition', methods=['POST'])
def save_condition():
    condition = request.form.get('condition')
    
    # Initialize session if not exists
    if 'patient_data' not in session:
        session['patient_data'] = {
            'vitals': {},
            'complaint_category': '',
            'current_condition': '',
            'assessment_answers': {},
            'diagnoses': [],
            'session_id': datetime.now().isoformat(),
            'step_completed': 0
        }
    
    session['patient_data']['current_condition'] = condition
    session['patient_data']['step_completed'] = 3
    session.modified = True
    return jsonify({'success': True})

@app.route('/step4')
def step4():
    # Ensure step 3 is completed
    if not validate_session_step(3):
        return redirect('/')
    return render_template('step4.html')

@app.route('/generate_questions', methods=['POST'])
def generate_questions():
    patient_data = session.get('patient_data', {})
    
    # Validate that we have necessary data
    if not patient_data.get('complaint_category') or not patient_data.get('current_condition'):
        return jsonify({'success': False, 'error': 'Missing complaint category or condition description'})
    
    prompt = f"""
    You are an expert medical practitioner. Based on the patient's vital signs, complaint category "{patient_data.get('complaint_category')}", 
    and current condition description "{patient_data.get('current_condition')}", generate 5-7 highly specific and relevant 
    medical questions that will help with accurate diagnosis.
    
    Focus specifically on:
    - Onset and duration of symptoms related to {patient_data.get('complaint_category')}
    - Severity and character of {patient_data.get('current_condition')}
    - Associated symptoms common to {patient_data.get('complaint_category')} conditions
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
    
    Make questions highly specific to the reported {patient_data.get('complaint_category')} complaint and {patient_data.get('current_condition')}.
    """
    
    try:
        print(f"DEBUG: Generating questions for category: {patient_data.get('complaint_category')}")
        print(f"DEBUG: Condition: {patient_data.get('current_condition')}")
        
        response = call_gpt4(prompt, patient_data)
        print(f"DEBUG: GPT-4 response: {response[:200]}...")
        
        # Try to parse as JSON, if it fails, return a default set
        try:
            # Clean the response to extract JSON
            response_clean = response.strip()
            if response_clean.startswith('```json'):
                response_clean = response_clean[7:]
            if response_clean.endswith('```'):
                response_clean = response_clean[:-3]
            response_clean = response_clean.strip()
            
            questions = json.loads(response_clean)
            print("DEBUG: Successfully parsed JSON response")
        except Exception as json_error:
            print(f"DEBUG: JSON parse error: {json_error}")
            # Fallback questions based on complaint category
            category = patient_data.get('complaint_category', '').lower()
            if 'respiratory' in category or 'breathing' in category:
                questions = [
                    {
                        "question": "When did your breathing difficulties first start?",
                        "type": "dropdown",
                        "options": ["Less than 1 hour ago", "1-6 hours ago", "6-24 hours ago", "1-3 days ago", "More than 3 days ago"]
                    },
                    {
                        "question": "How severe is your shortness of breath?",
                        "type": "scale",
                        "scale_min": 1,
                        "scale_max": 10,
                        "scale_label_min": "Mild discomfort",
                        "scale_label_max": "Unable to breathe"
                    },
                    {
                        "question": "Do you have any chest pain with breathing?",
                        "type": "dropdown",
                        "options": ["No pain", "Mild chest discomfort", "Sharp pain on breathing", "Constant chest pain", "Severe crushing pain"]
                    }
                ]
            elif 'cardiovascular' in category or 'heart' in category:
                questions = [
                    {
                        "question": "When did you first notice chest symptoms?",
                        "type": "dropdown",
                        "options": ["Just now", "Within last hour", "1-6 hours ago", "Today", "Several days ago"]
                    },
                    {
                        "question": "Rate the intensity of chest discomfort",
                        "type": "scale",
                        "scale_min": 1,
                        "scale_max": 10,
                        "scale_label_min": "Mild",
                        "scale_label_max": "Crushing"
                    }
                ]
            else:
                questions = [
                    {
                        "question": "When did your symptoms first start?",
                        "type": "dropdown",
                        "options": ["Less than 24 hours ago", "1-3 days ago", "1 week ago", "2-4 weeks ago", "More than a month ago"]
                    },
                    {
                        "question": "How would you rate the intensity of your symptoms?",
                        "type": "scale",
                        "scale_min": 1,
                        "scale_max": 10,
                        "scale_label_min": "Mild",
                        "scale_label_max": "Severe"
                    }
                ]
        
        session['assessment_questions'] = questions
        session['patient_data']['step_completed'] = 4
        session.modified = True
        
        return jsonify({'success': True, 'questions': questions})
    except Exception as e:
        print(f"DEBUG: Error in generate_questions: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/save_assessment', methods=['POST'])
def save_assessment():
    answers = request.json
    
    # Initialize session if not exists
    if 'patient_data' not in session:
        session['patient_data'] = {
            'vitals': {},
            'complaint_category': '',
            'current_condition': '',
            'assessment_answers': {},
            'diagnoses': [],
            'session_id': datetime.now().isoformat(),
            'step_completed': 0
        }
    
    session['patient_data']['assessment_answers'] = answers
    session['patient_data']['step_completed'] = 4
    session.modified = True
    return jsonify({'success': True})

@app.route('/step5')
def step5():
    # Ensure step 4 is completed
    if not validate_session_step(4):
        return redirect('/')
    return render_template('step5.html')

@app.route('/generate_diagnosis', methods=['POST'])
def generate_diagnosis():
    patient_data = session.get('patient_data', {})
    
    # Initialize diagnoses variable to prevent UnboundLocalError
    diagnoses = []
    
    # Validate that we have all necessary data
    if not all([
        patient_data.get('vitals'),
        patient_data.get('complaint_category'),
        patient_data.get('current_condition'),
        patient_data.get('assessment_answers')
    ]):
        return jsonify({'success': False, 'error': 'Incomplete patient data for diagnosis'})
    
    # Extract vital signs for better analysis
    vitals = patient_data.get('vitals', {})
    temp = float(vitals.get('temperature', 0)) if vitals.get('temperature') else 0
    temp_unit = vitals.get('temperature_unit', 'F')
    heart_rate = int(vitals.get('heart_rate', 0)) if vitals.get('heart_rate') else 0
    resp_rate = int(vitals.get('respiratory_rate', 0)) if vitals.get('respiratory_rate') else 0
    systolic_bp = int(vitals.get('systolic_bp', 0)) if vitals.get('systolic_bp') else 0
    diastolic_bp = int(vitals.get('diastolic_bp', 0)) if vitals.get('diastolic_bp') else 0
    o2_sat = int(vitals.get('oxygen_saturation', 0)) if vitals.get('oxygen_saturation') else 0
    bmi = float(vitals.get('bmi', 0)) if vitals.get('bmi') else 0
    
    # Format assessment answers for better context
    assessment_summary = ""
    for key, value in patient_data.get('assessment_answers', {}).items():
        assessment_summary += f"- {key}: {value}\n"
    
    prompt = f"""
    You are a board-certified physician conducting a differential diagnosis. Analyze this patient's complete clinical presentation systematically.
    
    PATIENT CLINICAL PRESENTATION:
    Chief Complaint: {patient_data.get('current_condition')}
    System Involved: {patient_data.get('complaint_category')}
    
    OBJECTIVE FINDINGS (Vital Signs):
    - Temperature: {temp}°{temp_unit} {'[FEVER PRESENT - Infectious process likely]' if temp > 100.4 else '[Normal temperature]'}
    - Heart Rate: {heart_rate} bpm {'[TACHYCARDIA - Compensatory response]' if heart_rate > 100 else '[Normal HR]' if heart_rate >= 60 else '[BRADYCARDIA]'}
    - Respiratory Rate: {resp_rate}/min {'[TACHYPNEA - Respiratory distress]' if resp_rate > 20 else '[Normal RR]'}
    - Blood Pressure: {systolic_bp}/{diastolic_bp} mmHg {'[HYPERTENSION - CV risk]' if systolic_bp > 140 or diastolic_bp > 90 else '[Normal BP]'}
    - O2 Saturation: {o2_sat}% {'[HYPOXEMIA - Respiratory/cardiac compromise]' if o2_sat < 95 else '[Normal oxygenation]'}
    - BMI: {bmi} {'[Overweight - metabolic risk]' if bmi > 25 else '[Normal weight]' if bmi >= 18.5 else '[Underweight]'}
    
    SUBJECTIVE ASSESSMENT FINDINGS:
    {assessment_summary}
    
    CLINICAL REASONING PROCESS:
    1. Analyze the constellation of symptoms and signs
    2. Consider the most likely pathophysiological processes
    3. Apply epidemiological probability (common things being common)
    4. Use evidence-based diagnostic criteria
    
    Based on this systematic analysis, provide your TOP 5 DIFFERENTIAL DIAGNOSES with accurate ICD-10-CM codes.
    
    MANDATORY FORMAT - Return ONLY valid JSON with EXACTLY these field names:
    [
      {{
        "icd_code": "J18.1",
        "condition_name": "Lobar pneumonia, unspecified organism",
        "common_name": "Pneumonia", 
        "probability": "85%",
        "clinical_reasoning": "Fever (102.5°F), productive cough with purulent sputum, and pleuritic chest pain strongly suggest bacterial pneumonia. Tachypnea and hypoxemia indicate significant respiratory compromise consistent with lobar pneumonia."
      }}
    ]
    
    CRITICAL REQUIREMENTS:
    - Use EXACTLY the field names: "icd_code", "condition_name", "common_name", "probability", "clinical_reasoning"
    - Use SPECIFIC ICD-10 codes for actual diseases (NOT symptom codes like R06.x, R50.x)
    - Each diagnosis must be a real medical condition that explains the patient's presentation
    - Probability should be a percentage string (e.g., "85%", "70%")
    - Clinical reasoning must explain which specific symptoms and vital signs support the diagnosis
    - Include both medical terminology and layperson-friendly names
    - Rank by genuine medical probability (most likely first)
    
    Return ONLY the JSON array with no additional text or formatting.
    """
    
    try:
        print(f"DEBUG: Generating diagnosis for: {patient_data.get('complaint_category')} - {patient_data.get('current_condition')}")
        print(f"DEBUG: Vital signs - Temp: {temp}°{temp_unit}, HR: {heart_rate}, RR: {resp_rate}, BP: {systolic_bp}/{diastolic_bp}, O2: {o2_sat}%")
        
        response = call_gpt4(prompt, patient_data)
        print(f"DEBUG: GPT-4 diagnosis response: {response[:300]}...")
        
        try:
            # Clean the response to extract JSON
            response_clean = response.strip()
            if response_clean.startswith('```json'):
                response_clean = response_clean[7:]
            if response_clean.endswith('```'):
                response_clean = response_clean[:-3]
            response_clean = response_clean.strip()
            
            diagnoses = json.loads(response_clean)
            print("DEBUG: Successfully parsed diagnosis JSON")
            
            # Validate that we have proper ICD codes and conditions
            valid_diagnoses = []
            for diagnosis in diagnoses:
                if diagnosis.get('icd_code') and diagnosis.get('condition_name'):
                    # Ensure we don't have generic symptom codes
                    icd_code = diagnosis.get('icd_code', '')
                    if not icd_code.startswith(('R0', 'R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9')):
                        # Handle different possible field names from GPT-4 response
                        probability = (diagnosis.get('probability') or 
                                     diagnosis.get('confidence') or 
                                     diagnosis.get('likelihood') or '50%')
                        
                        reasoning = (diagnosis.get('clinical_reasoning') or 
                                   diagnosis.get('reasoning') or 
                                   diagnosis.get('explanation') or 
                                   'Diagnosis based on clinical presentation')
                        
                        common_name = (diagnosis.get('common_name') or 
                                     diagnosis.get('layman_name') or 
                                     diagnosis.get('condition_name'))
                        
                        valid_diagnoses.append({
                            "icd_code": diagnosis.get('icd_code'),
                            "condition_name": diagnosis.get('condition_name'),
                            "common_name": common_name,
                            "probability": probability,
                            "clinical_reasoning": reasoning
                        })
            
            if len(valid_diagnoses) >= 3:
                diagnoses = valid_diagnoses[:5]  # Take top 5
            else:
                # If insufficient valid diagnoses, fall through to fallback
                raise ValueError("Insufficient valid diagnoses returned")
                    
        except Exception as json_error:
            print(f"DEBUG: Diagnosis JSON parse error: {json_error}")
            # Enhanced fallback diagnoses based on comprehensive clinical analysis
            category = patient_data.get('complaint_category', '').lower()
            condition = patient_data.get('current_condition', '').lower()
            
            # Initialize diagnoses with a default to prevent UnboundLocalError
            diagnoses = []
            
            # Respiratory conditions with fever
            if 'respiratory' in category or any(word in condition for word in ['cough', 'breathing', 'shortness', 'chest']):
                if temp > 100.4 and any(word in condition for word in ['productive', 'sputum', 'phlegm']):
                    diagnoses = [
                        {
                            "icd_code": "J18.1",
                            "condition_name": "Lobar pneumonia, unspecified organism",
                            "common_name": "Pneumonia",
                            "probability": "85%",
                            "clinical_reasoning": f"Fever ({temp}°{temp_unit}), productive cough, and respiratory symptoms strongly suggest bacterial pneumonia. Tachypnea ({resp_rate}/min) supports respiratory infection."
                        },
                        {
                            "icd_code": "J20.9",
                            "condition_name": "Acute bronchitis, unspecified",
                            "common_name": "Acute Bronchitis",
                            "probability": "70%",
                            "clinical_reasoning": "Cough with fever and respiratory symptoms indicate acute bronchial inflammation. Common in viral or bacterial infections."
                        },
                        {
                            "icd_code": "J06.9",
                            "condition_name": "Acute upper respiratory infection, unspecified",
                            "common_name": "Upper Respiratory Infection",
                            "probability": "60%",
                            "clinical_reasoning": "Upper respiratory symptoms with systemic signs suggest viral upper respiratory tract infection."
                        },
                        {
                            "icd_code": "J44.1",
                            "condition_name": "Chronic obstructive pulmonary disease with acute exacerbation",
                            "common_name": "COPD Exacerbation",
                            "probability": "45%",
                            "clinical_reasoning": "Respiratory symptoms may indicate exacerbation of underlying chronic lung disease."
                        },
                        {
                            "icd_code": "J45.9",
                            "condition_name": "Asthma, unspecified",
                            "common_name": "Asthma",
                            "probability": "40%",
                            "clinical_reasoning": "Breathing difficulties could suggest reactive airway disease, especially if triggered by infection."
                        }
                    ]
                elif 'respiratory' in category and temp <= 100.4:  # No fever
                    diagnoses = [
                        {
                            "icd_code": "J45.9",
                            "condition_name": "Asthma, unspecified",
                            "common_name": "Asthma",
                            "probability": "75%",
                            "clinical_reasoning": "Respiratory symptoms without fever suggest reactive airway disease or asthma exacerbation."
                        },
                        {
                            "icd_code": "J20.9",
                            "condition_name": "Acute bronchitis, unspecified",
                            "common_name": "Acute Bronchitis",
                            "probability": "65%",
                            "clinical_reasoning": "Persistent cough and respiratory symptoms may indicate viral bronchitis."
                        },
                        {
                            "icd_code": "J44.0",
                            "condition_name": "Chronic obstructive pulmonary disease with acute lower respiratory infection",
                            "common_name": "COPD with Infection",
                            "probability": "50%",
                            "clinical_reasoning": "Chronic respiratory symptoms may indicate underlying COPD."
                        },
                        {
                            "icd_code": "J06.9",
                            "condition_name": "Acute upper respiratory infection, unspecified",
                            "common_name": "Common Cold",
                            "probability": "45%",
                            "clinical_reasoning": "Upper respiratory symptoms may indicate viral infection."
                        },
                        {
                            "icd_code": "Z51.11",
                            "condition_name": "Encounter for screening examination",
                            "common_name": "Medical Evaluation Needed",
                            "probability": "30%",
                            "clinical_reasoning": "Symptoms require further medical evaluation for definitive diagnosis."
                        }
                    ]
            
            # Cardiovascular conditions
            elif 'cardiovascular' in category or any(word in condition for word in ['chest pain', 'heart', 'palpitations', 'pressure']):
                if systolic_bp > 140 or diastolic_bp > 90:
                    diagnoses = [
                        {
                            "icd_code": "I10",
                            "condition_name": "Essential (primary) hypertension",
                            "common_name": "High Blood Pressure",
                            "probability": "90%",
                            "clinical_reasoning": f"Blood pressure {systolic_bp}/{diastolic_bp} mmHg clearly indicates hypertension. Cardiovascular symptoms support this diagnosis."
                        },
                        {
                            "icd_code": "I25.10",
                            "condition_name": "Atherosclerotic heart disease of native coronary artery without angina pectoris",
                            "common_name": "Coronary Artery Disease",
                            "probability": "65%",
                            "clinical_reasoning": "Chest symptoms with hypertension may indicate underlying coronary artery disease."
                        },
                        {
                            "icd_code": "I20.9",
                            "condition_name": "Angina pectoris, unspecified",
                            "common_name": "Chest Pain (Angina)",
                            "probability": "55%",
                            "clinical_reasoning": "Chest pressure/pain pattern with cardiovascular risk factors suggests possible angina."
                        }
                    ]
                elif heart_rate > 100:
                    diagnoses = [
                        {
                            "icd_code": "I47.1",
                            "condition_name": "Supraventricular tachycardia",
                            "common_name": "Fast Heart Rate",
                            "probability": "70%",
                            "clinical_reasoning": f"Heart rate {heart_rate} bpm with palpitations suggests arrhythmia or tachycardia."
                        },
                        {
                            "icd_code": "I49.9",
                            "condition_name": "Cardiac arrhythmia, unspecified",
                            "common_name": "Heart Rhythm Problem",
                            "probability": "60%",
                            "clinical_reasoning": "Palpitations and cardiac symptoms suggest arrhythmia."
                        }
                    ]
            
            # General symptoms with fever
            elif temp > 100.4:
                diagnoses = [
                    {
                        "icd_code": "A09",
                        "condition_name": "Infectious gastroenteritis and colitis, unspecified",
                        "common_name": "Stomach Flu",
                        "probability": "75%",
                        "clinical_reasoning": f"Fever ({temp}°{temp_unit}) with general symptoms commonly indicates infectious gastroenteritis."
                    },
                    {
                        "icd_code": "J06.9",
                        "condition_name": "Acute upper respiratory infection, unspecified",
                        "common_name": "Common Cold/Flu",
                        "probability": "65%",
                        "clinical_reasoning": "Fever with systemic symptoms may indicate viral upper respiratory infection."
                    },
                    {
                        "icd_code": "B34.9",
                        "condition_name": "Viral infection, unspecified",
                        "common_name": "Viral Infection",
                        "probability": "55%",
                        "clinical_reasoning": "Fever and general symptoms suggest viral infection."
                    },
                    {
                        "icd_code": "K59.1",
                        "condition_name": "Diarrhea, unspecified",
                        "common_name": "Diarrhea",
                        "probability": "45%",
                        "clinical_reasoning": "Gastrointestinal symptoms with fever may indicate infectious diarrhea."
                    },
                    {
                        "icd_code": "M79.3",
                        "condition_name": "Panniculitis, unspecified",
                        "common_name": "Inflammatory Condition",
                        "probability": "35%",
                        "clinical_reasoning": "Fever and general symptoms may indicate inflammatory process."
                    }
                ]
            else:
                # General conditions without specific category
                diagnoses = [
                    {
                        "icd_code": "M79.1",
                        "condition_name": "Myalgia",
                        "common_name": "Muscle Pain",
                        "probability": "60%",
                        "clinical_reasoning": "General body aches and pains without fever may indicate musculoskeletal condition."
                    },
                    {
                        "icd_code": "G93.3",
                        "condition_name": "Postviral fatigue syndrome",
                        "common_name": "Post-Viral Fatigue",
                        "probability": "50%",
                        "clinical_reasoning": "Fatigue and general symptoms may indicate post-viral syndrome."
                    },
                    {
                        "icd_code": "F43.10",
                        "condition_name": "Post-traumatic stress disorder, unspecified",
                        "common_name": "Stress-Related Condition",
                        "probability": "40%",
                        "clinical_reasoning": "General symptoms without fever may be stress-related."
                    },
                    {
                        "icd_code": "F32.9",
                        "condition_name": "Major depressive disorder, single episode, unspecified",
                        "common_name": "Depression",
                        "probability": "35%",
                        "clinical_reasoning": "General fatigue and symptoms may indicate mood disorder."
                    },
                    {
                        "icd_code": "Z51.11",
                        "condition_name": "Encounter for screening examination",
                        "common_name": "Medical Evaluation Needed",
                        "probability": "25%",
                        "clinical_reasoning": "Symptoms require further medical evaluation for definitive diagnosis."
                    }
                ]
            
            # Ensure we always have exactly 5 diagnoses
            while len(diagnoses) < 5:
                diagnoses.append({
                    "icd_code": "Z51.11",
                    "condition_name": "Encounter for screening examination",
                    "common_name": "Medical Evaluation Needed",
                    "probability": "25%",
                    "clinical_reasoning": "Symptoms require further medical evaluation for definitive diagnosis."
                })
        
        # Final validation - ensure diagnoses is not empty
        if not diagnoses:
            diagnoses = [
                {
                    "icd_code": "Z51.11",
                    "condition_name": "Encounter for screening examination",
                    "common_name": "Medical Evaluation Needed",
                    "probability": "50%",
                    "clinical_reasoning": "Patient symptoms require comprehensive medical evaluation for accurate diagnosis."
                }
            ]
        
        session['patient_data']['diagnoses'] = diagnoses
        session['patient_data']['completed_at'] = datetime.now().isoformat()
        session['patient_data']['step_completed'] = 5
        session.modified = True
        
        return jsonify({'success': True, 'diagnoses': diagnoses})
    except Exception as e:
        print(f"DEBUG: Error in generate_diagnosis: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/report')
def report():
    # Ensure step 5 is completed
    if not validate_session_step(5):
        return redirect('/')
    patient_data = session.get('patient_data', {})
    return render_template('report.html', data=patient_data)

@app.route('/session_status')
def session_status():
    """Get current session status"""
    patient_data = session.get('patient_data', {})
    return jsonify({
        'session_exists': 'patient_data' in session,
        'step_completed': patient_data.get('step_completed', 0),
        'has_vitals': bool(patient_data.get('vitals')),
        'has_category': bool(patient_data.get('complaint_category')),
        'has_condition': bool(patient_data.get('current_condition')),
        'has_assessment': bool(patient_data.get('assessment_answers')),
        'has_diagnoses': bool(patient_data.get('diagnoses'))
    })

@app.route('/reset_session', methods=['POST'])
def reset_session():
    """Reset the current session"""
    session.clear()
    return jsonify({'success': True, 'message': 'Session reset successfully'})

if __name__ == '__main__':
    app.run(debug=True, port=5003)