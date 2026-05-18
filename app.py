import os
import threading
import json
import logging
from flask import Flask, request, jsonify, render_template, redirect, url_for, send_from_directory
from werkzeug.utils import secure_filename
from services.gemini_service import GeminiService
import time

# Configure logging
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
app.config['CROPS_FOLDER'] = os.path.join(app.config['UPLOAD_FOLDER'], 'crops')
app.config['ANSWER_KEYS_FOLDER'] = os.path.join(app.config['UPLOAD_FOLDER'], 'answer_keys')

os.makedirs(app.config['CROPS_FOLDER'], exist_ok=True)
os.makedirs(app.config['ANSWER_KEYS_FOLDER'], exist_ok=True)

gemini_service = GeminiService()

# In-memory data storage
exams = {}
questions = {}
grading_results = {}
grading_status = {}

def get_next_id(data_dict):
    return max(data_dict.keys()) + 1 if data_dict else 1

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        logger.warning("No file part in upload request.")
        return jsonify({'error': 'No file part'}), 400
    file = request.files['file']
    if file.filename == '':
        logger.warning("No selected file in upload request.")
        return jsonify({'error': 'No selected file'}), 400
    if file:
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        logger.info(f"File uploaded successfully: {filepath}")

        exam_id = get_next_id(exams)
        exams[exam_id] = {
            'id': exam_id,
            'filename': filename,
            'original_file_path': filepath,
            'answer_key_path': None,
            'questions': []
        }
        # Set a very early initial status
        grading_status[exam_id] = {'status': 'uploaded', 'progress': 5, 'current_step': '已上传，正在准备处理...'}
        logger.info(f"Exam {exam_id}: Created. Initial status 'uploaded'.")

        # Start the entire process in the background, including the slow split_exam_image call
        thread = threading.Thread(target=start_full_grading_process, args=(exam_id, filepath))
        thread.start()
        logger.info(f"Exam {exam_id}: Full grading process started in background thread.")

        # Return immediately so the user can see the grading page
        return jsonify({'redirect_url': url_for('grading', exam_id=exam_id)})

def start_full_grading_process(exam_id, filepath):
    """
    Runs the entire grading process in a background thread, 
    starting with the slow image splitting.
    """
    try:
        # 1. Splitting the image
        grading_status[exam_id].update({'status': 'splitting', 'progress': 15, 'current_step': '正在分割题目...'})
        logger.info(f"Exam {exam_id}: Status updated to 'splitting'. Progress: 15% - 正在分割题目")
        
        split_results = gemini_service.split_exam_image(filepath, app.config['CROPS_FOLDER'], exam_id)
        json_output_path = os.path.join(app.config['UPLOAD_FOLDER'], f"exam_{exam_id}_split_results.json")
        with open(json_output_path, 'w') as f:
            json.dump(split_results, f, indent=4)
        logger.info(f"Exam {exam_id}: Split results saved to {json_output_path}")

        # 2. Processing the split results (formerly process_exam)
        grading_status[exam_id].update({'status': 'processing', 'progress': 30, 'current_step': "正在处理切分结果..."})
        logger.info(f"Exam {exam_id}: Status updated to 'processing'. Progress: 30% - 正在处理切分结果...")

        if exam_id not in questions:
            questions[exam_id] = {}

        for result in split_results:
            q_id = get_next_id(questions[exam_id])
            question_data = {
                'id': q_id,
                'exam_id': exam_id,
                'question_index': result['question_number'],
                'image_path': result['image_path'],
                'standard_answer': None,
                'rubric': None,
                'max_score': 0
            }
            questions[exam_id][q_id] = question_data
            exams[exam_id]['questions'].append(q_id)
        logger.info(f"Exam {exam_id}: Populated {len(split_results)} questions.")

        # 3. Ready for the next step
        grading_status[exam_id].update({'status': 'awaiting_answer_key', 'progress': 40, 'current_step': '等待上传标准答案'})
        logger.info(f"Exam {exam_id}: Status updated to 'awaiting_answer_key'. Progress: 40% - 等待上传标准答案")

    except Exception as e:
        logger.error(f"Error in start_full_grading_process for Exam {exam_id}: {e}")
        grading_status[exam_id].update({
            'status': 'error',
            'progress': 0,
            'current_step': f'处理失败: {str(e)}',
            'error_message': str(e)
        })


@app.route('/grading/<int:exam_id>')
def grading(exam_id):
    return render_template('grading.html', exam_id=exam_id)

@app.route('/api/grading_status/<int:exam_id>')
def get_grading_status(exam_id):
    status = grading_status.get(exam_id, {'status': 'unknown', 'progress': 0, 'current_step': 'Initializing...'})
    if status['status'] == 'awaiting_answer_key':
        status['redirect_url'] = url_for('upload_rubric', exam_id=exam_id)
    if status['status'] == 'review_ready':
        status['redirect_url'] = url_for('review_enhanced', exam_id=exam_id)
    return jsonify(status)

@app.route('/rubric/<int:exam_id>')
def upload_rubric(exam_id):
    return render_template('rubric.html', exam_id=exam_id)

@app.route('/api/upload_answer_key/<int:exam_id>', methods=['POST'])
def upload_answer_key(exam_id):
    if 'file' not in request.files:
        logger.warning(f"Exam {exam_id}: No file part in answer key upload request.")
        return jsonify({'error': 'No file part'}), 400
    file = request.files['file']
    if file.filename == '':
        logger.warning(f"Exam {exam_id}: No selected file in answer key upload request.")
        return jsonify({'error': 'No selected file'}), 400
    if file:
        filename = f"answer_key_{exam_id}_{secure_filename(file.filename)}"
        filepath = os.path.join(app.config['ANSWER_KEYS_FOLDER'], filename)
        file.save(filepath)
        logger.info(f"Exam {exam_id}: Answer key uploaded to {filepath}")
        return jsonify({'file_path': filepath})

@app.route('/api/rubric/<int:exam_id>', methods=['POST'])
def submit_rubric(exam_id):
    data = request.json
    answer_key_path = data.get('answer_key_path')

    if exam_id in exams:
        exams[exam_id]['answer_key_path'] = answer_key_path
        grading_status[exam_id] = {'status': 'extracting_answers', 'progress': 50, 'current_step': '正在提取标准答案'}
        logger.info(f"Exam {exam_id}: Status updated to 'extracting_answers'. Progress: 50% - 正在提取标准答案")

        thread = threading.Thread(target=process_answers_and_grade, args=(exam_id, answer_key_path))
        thread.start()
        logger.info(f"Exam {exam_id}: Answer processing and grading thread started.")

    return jsonify({'redirect_url': url_for('grading', exam_id=exam_id)})

@app.route('/review_enhanced/<int:exam_id>')
def review_enhanced(exam_id):
    return render_template('review_enhanced.html', exam_id=exam_id)

@app.route('/api/review_data_enhanced/<int:exam_id>')
def review_data_enhanced(exam_id):
    results_file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"exam_{exam_id}_grading_results.json")
    if os.path.exists(results_file_path):
        try:
            with open(results_file_path, 'r', encoding='utf-8') as f:
                results = json.load(f)
            logger.info(f"Exam {exam_id}: Retrieved {len(results)} results from {results_file_path}")
            return jsonify(results)
        except Exception as e:
            logger.error(f"Error reading results file for Exam {exam_id}: {e}")
            return jsonify([])
    else:
        logger.warning(f"Exam {exam_id}: Grading results file not found at {results_file_path}. The grading process may not be complete. Falling back to in-memory data.")
        # Fallback to in-memory data if the file doesn't exist yet
        exam_questions = questions.get(exam_id, {})
        results_list = []
        for q_id, question_data in exam_questions.items():
            result = grading_results.get(q_id, {})
            full_result = {**question_data, **result}
            full_result['result_id'] = result.get('id')
            results_list.append(full_result)
        return jsonify(results_list)
@app.route('/api/update_grade', methods=['POST'])
def update_grade():
    data = request.json
    result_id = data.get('result_id')
    exam_id = data.get('exam_id')
    
    if not exam_id:
        # Fallback if exam_id not provided (backward compatibility or error)
        logger.warning("No exam_id provided in update_grade")
        return jsonify({'error': 'exam_id is required'}), 400

    # 1. Update in-memory if available (optional but good for consistency during session)
    if result_id in grading_results:
        grading_results[result_id]['score'] = data['score']
        grading_results[result_id]['feedback'] = data['feedback']
        grading_results[result_id]['reviewed_by_human'] = True

    # 2. Update the JSON file (Source of Truth)
    results_file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"exam_{exam_id}_grading_results.json")
    if os.path.exists(results_file_path):
        try:
            with open(results_file_path, 'r', encoding='utf-8') as f:
                results = json.load(f)
            
            updated = False
            for res in results:
                if res.get('result_id') == result_id:
                    res['score'] = data['score']
                    res['feedback'] = data['feedback']
                    res['reviewed_by_human'] = True
                    updated = True
                    break
            
            if updated:
                with open(results_file_path, 'w', encoding='utf-8') as f:
                    json.dump(results, f, indent=4, ensure_ascii=False)
                logger.info(f"Updated JSON file for Exam {exam_id}, Result {result_id}")
            else:
                logger.warning(f"Result {result_id} not found in JSON for Exam {exam_id}")
                
        except Exception as e:
            logger.error(f"Failed to update JSON file: {e}")
            return jsonify({'error': str(e)}), 500
    else:
         logger.warning(f"Results file not found for Exam {exam_id}")

    return jsonify({'success': True})

@app.route('/api/batch_update_review', methods=['POST'])
def batch_update_review():
    data = request.json
    result_ids = data['result_ids']
    reviewed = data['reviewed']
    exam_id = data.get('exam_id') # We might need to update frontend for this too if batch is used

    # Update in-memory
    for result_id in result_ids:
        if result_id in grading_results:
            grading_results[result_id]['reviewed_by_human'] = reviewed
    
    # Update file if exam_id is known (batch usually happens on one exam)
    # Note: If frontend doesn't send exam_id for batch yet, this part won't run, 
    # but the individual update_grade is the priority now.
    if exam_id:
        results_file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"exam_{exam_id}_grading_results.json")
        if os.path.exists(results_file_path):
             try:
                with open(results_file_path, 'r', encoding='utf-8') as f:
                    results = json.load(f)
                
                updated = False
                for res in results:
                    if res.get('result_id') in result_ids:
                        res['reviewed_by_human'] = reviewed
                        updated = True
                
                if updated:
                    with open(results_file_path, 'w', encoding='utf-8') as f:
                        json.dump(results, f, indent=4, ensure_ascii=False)
                    logger.info(f"Batch updated JSON file for Exam {exam_id}")
             except Exception as e:
                logger.error(f"Failed to update JSON file in batch: {e}")

    return jsonify({'success': True})

def save_results_to_json(exam_id):
    """Helper to sync in-memory grading_results to JSON file."""
    exam_questions = questions.get(exam_id, {})
    final_results = []
    for q_id, question_data in exam_questions.items():
        result_data = {}
        for res_id, res in grading_results.items():
            if res.get('question_id') == q_id:
                result_data = res
                break
        
        full_result = {**question_data, **result_data}
        full_result['result_id'] = result_data.get('id')
        final_results.append(full_result)
    
    results_file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"exam_{exam_id}_grading_results.json")
    with open(results_file_path, 'w', encoding='utf-8') as f:
        json.dump(final_results, f, indent=4, ensure_ascii=False)
    logger.info(f"Synced changes for Exam {exam_id} to {results_file_path}")

@app.route('/report/<int:exam_id>')
def report(exam_id):
    report_content = "This is a placeholder for the generated report."
    grading_status[exam_id] = {'status': 'completed', 'progress': 100, 'current_step': '批改完成'}
    logger.info(f"Exam {exam_id}: Status updated to 'completed'. Progress: 100% - 批改完成")
    return render_template('report.html', exam_id=exam_id, report_content=report_content)

from services.pdf_service import generate_pdf_report

@app.route('/api/export_pdf/<int:exam_id>')
def export_pdf(exam_id):
    logger.info(f"Export PDF requested for exam {exam_id}")
    
    # 1. Get Results (Memory first, then file)
    results_file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"exam_{exam_id}_grading_results.json")
    results = []
    
    if os.path.exists(results_file_path):
        try:
            with open(results_file_path, 'r', encoding='utf-8') as f:
                results = json.load(f)
        except Exception as e:
            logger.error(f"Error reading results for PDF: {e}")
            
    if not results:
        # Fallback to in-memory if file read fails or empty (though review should have saved it)
        exam_questions = questions.get(exam_id, {})
        for q_id, question_data in exam_questions.items():
            result_data = {}
            for res_id, res in grading_results.items():
                if res.get('question_id') == q_id:
                    result_data = res
                    break
            full_result = {**question_data, **result_data}
            full_result['result_id'] = result_data.get('id')
            results.append(full_result)
    
    # Sort results by question index
    results.sort(key=lambda x: x.get('question_index', 0))

    if not results:
         return "No results found to generate report.", 404

    # 2. Generate PDF
    pdf_filename = f"report_exam_{exam_id}.pdf"
    pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], pdf_filename)
    
    # Use current working directory as base_dir for resolving relative paths in 'static/...'
    base_dir = os.getcwd()
    
    success = generate_pdf_report(exam_id, results, pdf_path, base_dir)
    
    if success and os.path.exists(pdf_path):
        inline = request.args.get('inline', 'false').lower() == 'true'
        return send_from_directory(app.config['UPLOAD_FOLDER'], pdf_filename, as_attachment=not inline)
    else:
        return "Failed to generate PDF report.", 500


@app.route('/api/all_exams')
def all_exams():
    logger.info("All exams data requested.")
    return jsonify({'exams': exams, 'questions': questions, 'grading_results': grading_results})

def process_exam(exam_id, split_results):
    """Processes the already-split exam results to populate questions."""
    grading_status[exam_id]['status'] = 'processing'
    grading_status[exam_id]['progress'] = 30
    grading_status[exam_id]['current_step'] = "正在从切分结果填充问题..."
    logger.info(f"Exam {exam_id}: Status updated to 'processing'. Progress: 30% - 正在从切分结果填充问题...")

    if exam_id not in questions:
        questions[exam_id] = {}

    for result in split_results:
        q_id = get_next_id(questions[exam_id])
        question_data = {
            'id': q_id,
            'exam_id': exam_id,
            'question_index': result['question_number'],
            'image_path': result['student_answer_image_path'],
            'standard_answer': None,
            'rubric': None,
            'max_score': 0
        }
        questions[exam_id][q_id] = question_data
        exams[exam_id]['questions'].append(q_id)
    logger.info(f"Exam {exam_id}: Populated {len(split_results)} questions from split results.")

    grading_status[exam_id]['status'] = 'awaiting_answer_key'
    grading_status[exam_id]['progress'] = 40
    grading_status[exam_id]['current_step'] = '等待上传标准答案'
    logger.info(f"Exam {exam_id}: Status updated to 'awaiting_answer_key'. Progress: 40% - 等待上传标准答案")

def process_answers_and_grade(exam_id, answer_key_path):
    grading_status[exam_id].update({'status': 'extracting_answers', 'progress': 60, 'current_step': '正在提取标准答案...'})
    logger.info(f"Exam {exam_id}: Status updated to 'extracting_answers'. Progress: 60% - 正在提取标准答案...")

    try:
        extracted_answers = gemini_service.extract_answer_key(answer_key_path)
    except Exception as e:
        logger.error(f"Exam {exam_id}: Failed to extract answer key after retries. Error: {e}")
        grading_status[exam_id].update({
            'status': 'error',
            'progress': 0,
            'current_step': f'提取标准答案失败: {str(e)}',
            'error_message': str(e)
        })
        return

    if not extracted_answers:
        logger.warning(f"Exam {exam_id}: No answers extracted from key.")
        grading_status[exam_id].update({
            'status': 'error',
            'progress': 0,
            'current_step': '提取标准答案失败: 未识别到题目',
            'error_message': 'Could not extract any answers from the provided file.'
        })
        return

    logger.info(f"Exam {exam_id}: Extracted {len(extracted_answers)} answers from answer key.")

    # Save the extracted answers to a JSON file for review
    extracted_answers_path = os.path.join(app.config['UPLOAD_FOLDER'], f"exam_{exam_id}_extracted_answers.json")
    with open(extracted_answers_path, 'w', encoding='utf-8') as f:
        json.dump(extracted_answers, f, indent=4, ensure_ascii=False)
    logger.info(f"Exam {exam_id}: Saved extracted answers to {extracted_answers_path}")
    
    exam_questions = questions.get(exam_id, {})
    for answer in extracted_answers:
        for q_id, q_data in exam_questions.items():
            if q_data['question_index'] == answer['question_number']:
                q_data['standard_answer'] = answer['standard_answer']
                q_data['max_score'] = answer['max_score']
                logger.debug(f"Exam {exam_id} Q{q_data['question_index']}: Updated standard answer and max score.")
                break

    grading_status[exam_id].update({'status': 'grading', 'progress': 75, 'current_step': '正在自动批改题目...'})
    logger.info(f"Exam {exam_id}: Status updated to 'grading'. Progress: 75% - 正在自动批改题目...")

    for q_id, result in exam_questions.items():
        if result['image_path'] and result['standard_answer']:
            try:
                grade_result = gemini_service.grade_question(
                    result['image_path'],
                    result['standard_answer'],
                    "Score based on the standard answer.", # Simplified rubric
                    result['max_score']
                )
                
                result_id = get_next_id(grading_results)
                grading_results[result_id] = {
                    'id': result_id,
                    'question_id': q_id,
                    'student_text': grade_result.get('student_answer_text'),
                    'score': grade_result.get('score'),
                    'feedback': grade_result.get('feedback'),
                    'confidence': grade_result.get('confidence'),
                    'manual_review_needed': grade_result.get('confidence', 1.0) < 0.8,
                    'reviewed_by_human': False
                }
                logger.info(f"Exam {exam_id} Q{result['question_index']}: Graded score {grade_result.get('score')}")
            except Exception as e:
                logger.error(f"Error grading Exam {exam_id} Q{result['question_index']}: {e}")
                result_id = get_next_id(grading_results)
                grading_results[result_id] = {
                    'id': result_id,
                    'question_id': q_id,
                    'student_text': "Error grading this question.",
                    'score': 0,
                    'feedback': f"System Error: {str(e)}",
                    'confidence': 0.0,
                    'manual_review_needed': True,
                    'reviewed_by_human': False
                }

    # After grading, compile and save the final results to a JSON file
    final_results = []
    for q_id, question_data in exam_questions.items():
        result_data = {}
        # Find the corresponding result in grading_results
        for res_id, res in grading_results.items():
            if res.get('question_id') == q_id:
                result_data = res
                break
        
        full_result = {**question_data, **result_data}
        full_result['result_id'] = result_data.get('id')
        final_results.append(full_result)
    
    results_file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"exam_{exam_id}_grading_results.json")
    with open(results_file_path, 'w', encoding='utf-8') as f:
        json.dump(final_results, f, indent=4, ensure_ascii=False)
    logger.info(f"Exam {exam_id}: Final grading results saved to {results_file_path}")

    grading_status[exam_id].update({'status': 'review_ready', 'progress': 90, 'current_step': '准备人工审核'})
    logger.info(f"Exam {exam_id}: Status updated to 'review_ready'. Progress: 90% - 准备人工审核")

if __name__ == '__main__':
    app.run(debug=True, port=5001)
