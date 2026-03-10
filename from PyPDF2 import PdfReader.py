from openai import OpenAI
from fastapi import FastAPI, UploadFile, File
import json
import io

import uvicorn
app = FastAPI()
from PyPDF2 import PdfReader 




client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key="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")


def get_response(prompt): # defining the prompt for the model and to extract the required information in the required format
    response = client.chat.completions.create(
        model="openai/gpt-5.3-codex",
        messages=[
            {"role": "system", "content": "This is a syllabus, I want you to extract the week/weekly course outline in the document into a JSON file with a given structure, however ONLY include the weeks where there are events(assignments,exams, or even vacations). and do not include weeks with no events as we want to insert this information into a calendar, and the JSon structure should be like the following{ coursename(from the document):{   start_date : YYYY-MM-DD,  end_date : YYYY-MM-DD,  Course_name : course name and course code,  events : event in the date},} and so on and include no other text other than the extracted data"},
            {"role": "user", "content": prompt}
        ]
    )
    try: #cleaning up the response to extract only the JSON data
    
        content = response.choices[0].message.content
        start_idx = content.find("{")
        end_idx = content.rfind("}")
    
    
        if start_idx == -1 or end_idx == -1: # checking if the response contains valid JSON data
    
            return {"error": "Invalid JSON format in the response"}
    
        cleaned_response = content[start_idx:end_idx+1] 
        return cleaned_response # returning the cleaned JSON data
    

    except Exception as e: # handling any exceptions that may occur during the parsing of the response
        return {"error": f"An error occurred while parsing the response: {str(e)}"}




   # extracting the table of contents from the pdf to feed as a prompt
def get_pdf_text(file_path):
    
    reader = PdfReader(file_path)
    number_of_pages = len(reader.pages)
    fulltext = ""
    
    for page in reader.pages:
        text = page.extract_text()
        fulltext += text
    
    return fulltext


def extract_toc_from_pdf(extracted_text):
    
    response = get_response(extracted_text)
    
    
    json_data = json.loads(response)
    with open('output.json', 'w') as json_file:
        json.dump(json_data, json_file, indent=4)   
    return json_data


@app.get("/") # defining the root endpoint for the API
def read_root():
    return {"Hello": "World"}

@app.post("/uploadfile/") # defining the endpoint to upload the pdf file
async def create_upload_file(file: UploadFile = File(...)):
    contents = await file.read()
    pdf_text = io.BytesIO(contents)
    text = get_pdf_text(pdf_text)
    generated_json = extract_toc_from_pdf(text)
    return {"filename": file.filename, "generated_json": generated_json}
@app.get("/getjson/") # defining the endpoint to get the extracted json file
def get_json():
    with open('output.json', 'r') as json_file:
        data = json.load(json_file)
    return data

uvicorn.run(app, host="127.0.0.1", port=8000)