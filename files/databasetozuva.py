from datetime import datetime
import zipfile
from files.zdai import ZDAISDK, DocumentClassificationRequest, LanguageClassificationRequest, OCRRequest, FieldExtractionRequest
import time
import os
import json
import shutil
# import imagesize
import posixpath
from .models import ProjectFile, UserContractTypeDetail, UserContractTypeMaster, CatalogDetail
from aavanam.settings import CHANGE_DIR, MEDIA_ROOT
import files.recognition_results_pb2 as rr_pb2
import spacy
import fitz  # PyMuPDF
import io
import pytesseract
from pdf2image import convert_from_path
from PyPDF2 import PdfWriter, PdfReader



nlp = spacy.load("en_core_web_sm")


sdk = ZDAISDK(from_config = True)

def ocr_process(filepath):

    sdk = ZDAISDK(url   = 'https://us.app.zuva.ai/api/v2',
              token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJvcmdfaWQiOiJvcmdfQVJjdG5OaTdFVmFNUjIzRCIsInRvayI6ImNuMW5oYjRjY3B2YzczYTJtaDNnIiwidSI6ImF1dGgwfDYyOTZiMjczY2ZlODU5MDA2OWE5NzFlYiJ9.FCj5kvRCQ2C0mzSIHmcmW2mJm8r7Luk00UiWYWdi8a0'
            )

    name_zip = filepath
    name_zip = name_zip.replace('.pdf', '.zip').replace('.PDF', '.zip')
    print("Zipfile", name_zip)
    try:
        file_name = os.path.splitext(filepath)[0]
        print("filepath without ext", file_name)
        os.makedirs(file_name)
    except FileExistsError:
        print(f"The directory '{file_name}' already exists.")
        pass

    with open(filepath, 'rb') as f:
        file, _ = sdk.file.create(content=f.read())
    
    print(f'Created {file.id}')
    requests = []
    requests.extend(sdk.ocr.create(file_ids = [file.id])[0])
    while len(requests) > 0:
        for request in requests:
            print(request.type, request.id, request.status)
            request.update()
            if request.is_finished():
                if request.is_type(OCRRequest):
                    text = request.get_text()
                    img = request.get_images()
                    layouts = sdk.ocr.get_layouts(request_id=request.id).response.content
                    with open(name_zip, "wb") as f:
                        f.write(img.response.content)
                    print(f'Finished: {text[0:50]}')
                    with zipfile.ZipFile(name_zip, 'r') as zip_ref:
                        zip_ref.extractall(file_name)
                    print(f'Finished: {text[0:50]}')
                requests.remove(request)
        time.sleep(2)
    doc = rr_pb2.Document()
    doc.ParseFromString(layouts)
    print(len(doc.pages))
    for i, page in enumerate(doc.pages, 1):
        # print("ocr page size", page)
        if i == 1:
            width = page.width
            height = page.height
    return width, height

def update_project_file(name, file_id, f_name):
    f = ProjectFile.objects.get(file_path=name)
    dest = f.viewer_path
    f.zuva_file_id = file_id
    f.file_name = f_name
    f.file_status = "Being Processed"
    pdf_name = f.file_name
    f.save()
    return f, dest, pdf_name

def update_file_status_to_error(file_name):
    # Update the file status to "error in process" here
    # You can access your database or any other mechanism to update the file status
    # For example, if you have a model for file status, update it here
    file = ProjectFile.objects.get(file_path=file_name)
    file.file_status = "error in process"
    file.save()

def is_searchable_page(page):
    text = page.get_text()
    return bool(text.strip())

def is_searchable_pdf(pdf_path, threshold=1):
    try:
        doc = fitz.open(pdf_path)
        searchable_count = 0
        total_pages = doc.page_count

        for page_num in range(total_pages):
            page = doc[page_num]
            if is_searchable_page(page):
                searchable_count += 1

        searchability_percentage = searchable_count / total_pages
        return searchability_percentage >= threshold
    except Exception as e:
        print(f"Error: {e}")
        return False
    
def convert_non_searchable_to_searchable(input_pdf_path):
    print("input pdf file path", input_pdf_path)
    images = convert_from_path(input_pdf_path, dpi=300)

    pdf_writer = PdfWriter()
    for i, image in enumerate(images):
        image_text = pytesseract.image_to_pdf_or_hocr(image, lang='eng', config='--psm 1')
        stream = io.BytesIO(image_text)
        pdf_reader = PdfReader(stream)
        page = pdf_reader.pages[0]
        pdf_writer.add_page(page)
        print("check the loop value i-->", i)

    with open(input_pdf_path, 'wb') as output_file:
        pdf_writer.write(output_file)

def Zuvaallpdfcatalog(folder_name, DefaultCType, serviceUrl, serviceToken, dateFormat, ocr):
    try:
        sdk = ZDAISDK(url   = serviceUrl,
                token = serviceToken
                )

        fields = sdk.fields.get()[0]

        print("folder_name in process", folder_name)
        name = folder_name[0]
        print("name[0]", name)
        # name=name[0]
        # print("name", name)
        path=os.path.join(MEDIA_ROOT, name)
        print("path", path)
        name_zip = path
        # name_zip = name_zip.replace('.pdf', '.zip')
        name_zip = name_zip.replace('.PDF', '.zip').replace('.pdf', '.zip')
        print("Zipfile", name_zip)
        file_name = os.path.splitext(path)[0]
        print("filepath without ext", file_name)
        if ocr:
            if is_searchable_pdf(path):
                print('i am running')
                print('searchble file ')
            else:
                print('pdf is not primarly searchable')
                print("path", path)
                convert_non_searchable_to_searchable(path)
                print(f'{path} now the file converted to searchble file')

        f_name = os.path.basename(file_name)

        with open(path, 'rb') as f:
            file, _ = sdk.file.create(content=f.read())
        
        print(f'Created {file.id}')
        f, dest, pdf_name = update_project_file(name, file.id, f_name)

        requests = []
        requests.extend(sdk.classification.create(file_ids = [file.id])[0])

        while len(requests) > 0:
            for request in requests:
                print(request.type, request.id, request.status)
                request.update()
                if request.is_finished():
                    if request.is_type(DocumentClassificationRequest):
                        print(f'Finished: {request.classification}, {request.is_contract}')

                    requests.remove(request)
            time.sleep(2)
        print("Classification", request.classification)
        dtype = request.classification
        requests = []
        requests.extend(sdk.language.create(file_ids = [file.id])[0])
        while len(requests) > 0:
            for request in requests:
                print(request.type, request.id, request.status)
                request.update()
                if request.is_finished():
                    if request.is_type(LanguageClassificationRequest):
                        print(f'Finished: {request.language}')

                    requests.remove(request)
            time.sleep(2)
        file_language = request.language
        print("Document classification, language", dtype, file_language)
        print("Default contract type", DefaultCType)
        contract_type = UserContractTypeDetail.objects.filter(user_contract_type_master= DefaultCType)
        default_contract_type = UserContractTypeMaster.objects.get(id=DefaultCType)
        field = contract_type.values_list("field_name" , flat=True)
        print("Field", field)
        print("Field_Name", field )
        data = contract_type.values_list("field_name" , flat=True)
        FieldId = contract_type.values_list("field_name","field_id" , flat=False)
        field_name=[]
        field_arr = []
        for item in data:
            field_name.append(item)
        print(field_name)
        for i in FieldId:
            field_arr.append(i)
        print(field_arr)
        field_names = field_name
        requests = []
        requests.extend(sdk.extraction.create(file_ids = [file.id], field_ids = [f.id for f in fields if f.name in field_names])[0])
        while len(requests) > 0:
            for request in requests:
                print(request.type, request.id, request.status)
                request.update()
                if request.is_finished():
                    if request.is_type(FieldExtractionRequest):
                        for result in request.get_results():
                            print(result.field_id, result.text)
                    requests.remove(request)
            time.sleep(2)
        directory = os.getcwd()
        dir=directory.replace(os.sep, posixpath.sep)
        old_name = os.path.join(dir, 'json_data.json')
        print("old_name", old_name)
        new_name = path
        source = path
        destination_folder = os.path.join(CHANGE_DIR, dest)
        
        file_name = os.path.basename(source)

        # Replace .PDF with .pdf in the file name
        new_file_name = file_name.replace('.PDF', '.pdf').replace('.pdf', '.pdf')

        # Create the destination path with the new file name
        destination = os.path.join(destination_folder, new_file_name)
        des = shutil.copy(source, destination)
        print("Destination path_pdf:", des)
        # new_name = path.replace('.pdf', '.json')
        new_name = path.replace('.PDF', '.json').replace('.pdf', '.json')
        print("Zuvajsonpath", new_name) 
        os.rename(old_name, new_name)
        width, height = ocr_process(path)
        print(width, height)
        wid = width
        hgt = height
        i=ProjectFile.objects.get(file_path=name)
        i.height = hgt
        i.width = wid
        i.contract_type = default_contract_type
        i.document_type = dtype
        i.language = file_language
        i.save()
        parseJsonFiles(new_name, name, field_arr, hgt, wid, pdf_name, dateFormat)
    except Exception as e:
        # Handle other exceptions that may occur
        print("Error:", str(e))
        # Update the file status to "error in process"
        print("folder_name in process", folder_name)
        name = folder_name[0]
        update_file_status_to_error(name)

def Zuvaallpdfuser(folder_name, userContractType, serviceUrl, serviceToken, dateFormat, ocr):
    try:
        
        print("parameters", folder_name, userContractType, serviceUrl, serviceToken, dateFormat, ocr)
        sdk = ZDAISDK(url   = serviceUrl,
                token = serviceToken
                )
        
        # sdk = ZDAISDK(url   = 'https://us.app.zuva.ai/api/v2',
        #       token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJvcmdfaWQiOiJvcmdfQVJjdG5OaTdFVmFNUjIzRCIsInRvayI6ImNuMW5oYjRjY3B2YzczYTJtaDNnIiwidSI6ImF1dGgwfDYyOTZiMjczY2ZlODU5MDA2OWE5NzFlYiJ9.FCj5kvRCQ2C0mzSIHmcmW2mJm8r7Luk00UiWYWdi8a0'
        #     )

        print("sdk", sdk, sdk.fields)
        fields = sdk.fields.get()[0]
        # fields, _ = sdk.fields.get()
        name = folder_name[0]

        print("name", name)
        path=os.path.join(MEDIA_ROOT, name)
        print("path", path)
        name_zip = path
        # name_zip = name_zip.replace('.pdf', '.zip')
        name_zip = name_zip.replace('.PDF', '.zip').replace('.pdf', '.zip')
        print("Zipfile", name_zip)
        file_name = os.path.splitext(path)[0]
        print("filepath without ext", file_name)
        if ocr:
            if is_searchable_pdf(path):
                print('i am running')
                print('searchble file ')
            else:
                print('pdf is not primarly searchable')
                convert_non_searchable_to_searchable(path)
                print(f'{path} now the file converted to searchble file')


        f_name = os.path.basename(file_name)

        with open(path, 'rb') as f:
            file, _ = sdk.file.create(content=f.read())
        
        print(f'Created {file.id}')
        f, dest, pdf_name = update_project_file(name, file.id, f_name)
        requests = []
        requests.extend(sdk.classification.create(file_ids = [file.id])[0])

        while len(requests) > 0:
            for request in requests:
                print(request.type, request.id, request.status)
                request.update()
                if request.is_finished():
                    if request.is_type(DocumentClassificationRequest):
                        print(f'Finished: {request.classification}, {request.is_contract}')

                    requests.remove(request)
            time.sleep(2)
        print("Classification", request.classification)
        dtype = request.classification
        requests = []
        requests.extend(sdk.language.create(file_ids = [file.id])[0])
        while len(requests) > 0:
            for request in requests:
                print(request.type, request.id, request.status)
                request.update()
                if request.is_finished():
                    if request.is_type(LanguageClassificationRequest):
                        print(f'Finished: {request.language}')

                    requests.remove(request)
            time.sleep(2)
        file_language = request.language
        print("Document classification, language", dtype, file_language)
        userctype_id = UserContractTypeMaster.objects.get(id=userContractType)
        print("Field", userctype_id )
        contract_type = UserContractTypeDetail.objects.filter(user_contract_type_master=userContractType)
        field = contract_type.values_list("field_name" , flat=True)
        print("Field", field )
        data = contract_type.values_list("field_name" , flat=True)
        FieldId = contract_type.values_list("field_name","field_id" , flat=False)
        field_name=[]
        field_arr = []
        for item in data:
            field_name.append(item)
        print(field_name)
        for i in FieldId:
            field_arr.append(i)
        print(field_arr)
        field_names = field_name
        requests = []
        requests.extend(sdk.extraction.create(file_ids = [file.id], field_ids = [f.id for f in fields if f.name in field_names])[0])
        print(requests)
        while len(requests) > 0:
            for request in requests:
                print(request.type, request.id, request.status)
                request.update()
                if request.is_finished():
                    if request.is_type(FieldExtractionRequest):
                        for result in request.get_results():
                            print(result.field_id, result.text)
                    requests.remove(request)
            time.sleep(2)
        directory = os.getcwd()
        dir=directory.replace(os.sep, posixpath.sep)
        old_name = os.path.join(dir, 'json_data.json')
        print("old_name", old_name)
        new_name = path
        source = path
        destination_folder = os.path.join(CHANGE_DIR, dest)
        
        file_name = os.path.basename(source)

        # Replace .PDF with .pdf in the file name
        new_file_name = file_name.replace('.PDF', '.pdf').replace('.pdf', '.pdf')

        # Create the destination path with the new file name
        destination = os.path.join(destination_folder, new_file_name)
        des = shutil.copy(source, destination)
        print("Destination path_pdf:", des)
        # new_name = path.replace('.pdf', '.json')
        new_name = path.replace('.PDF', '.json').replace('.pdf', '.json')
        print("Zuvajsonpath", new_name) 
        os.rename(old_name, new_name)
        width, height = ocr_process(path)
        print(width, height)
        wid = width
        hgt = height
        i=ProjectFile.objects.get(file_path=name)
        i.height = hgt
        i.width = wid
        i.contract_type = userctype_id
        i.document_type = dtype
        i.language = file_language
        i.save()
        parseJsonFiles(new_name, name, field_arr, hgt, wid, pdf_name, dateFormat)   
    except Exception as e:
        # Handle other exceptions that may occur
        print("Error:", str(e))
        # Update the file status to "error in process"
        print("folder_name in process", folder_name)
        name = folder_name[0]
        update_file_status_to_error(name)

def ComFieldId(field_id, field_arr):
    com_text = ""
    for r in field_arr:
        if r[1] == field_id:
            com_text = r[0]
        # print(com_text)
    return com_text

def BoundstoRect(bbox, width, height):
    rect_list = []
    for box in bbox:
        page = box.get("page")
        bounds = box.get("bounds")
        for bound in bounds:
            top = bound.get('top')
            left = bound.get('left')
            right = bound.get('right')
            bottom = bound.get('bottom')
            rect =dict(x1=left, y1=top, x2=right, y2=bottom, width=width, height=height, pageNumber=page)
            rect_list.append(rect)
        
    return rect_list

def BoundingRect(bbox, pagestart, width, height):
    for box in bbox:
        page = box.get("page")
        bounds = box.get("bounds")
        if page == pagestart:
            for bound in bounds:
                if bound == bounds[0]:
                    top = bound.get('top')
                    left = bound.get('left')
                    right = bound.get('right')
                    bottom = bound.get('bottom')
                    boundrect =dict(x1=left, y1=top, x2=right, y2=bottom, width=width, height=height, pageNumber=page)
            
    return boundrect

def datefmtspacy(input_date_str):
    # input string date
    # input_date_str = "1st day of June 2004 (\u201cEffective Date\u201d)"
    print("input_date_str", input_date_str)
    # process the input date string with spaCy
    doc = nlp(input_date_str)
    # initialize variables to hold the day, month, and year
    day = None
    month = None
    year = None

    # iterate over the tokens in the spaCy document
    for token in doc:
        # check if the token is a digit
        if token.is_digit:
            # check if the digit represents a year
            if len(token.text) == 4:
                year = token.text
            # otherwise, assume the digit represents a day
            else:
                day = token.text
        # check if the token is a month name
        elif token.ent_type_ == "DATE" and len(token.text.split()) == 1:
            month = token.text

    # if day is still None, try to find it in the original string
    if day is None:
        for token in doc:
            if token.text.endswith("th") or token.text.endswith("st") or token.text.endswith("nd") or token.text.endswith("rd"):
                day = token.text[:-2]
                break

    # if we haven't found the day yet, assume it's the first day of the month
    if day is None:
        day = "1"

    # convert the month name to a number
    # if month is not None:
    #     month = datetime.datetime.strptime(month, "%B").month

    if month is not None:
        try:
            month = datetime.strptime(month, "%B").month
        except ValueError:
            try:
                # Attempt to parse the input data using '%b' format specifier
                parsed_date = datetime.strptime(month, '%b %d, %Y').month
                print('Parsed date:', parsed_date)
            except ValueError:
                # If the input data doesn't match '%b' format specifier, handle the error
                print('Invalid input format. Attempting to parse with a different format...')
                try:
                    # Attempt to parse the input data using a different format specifier, e.g., '%B' for full month name
                    parsed_date = datetime.strptime(month, '%B %d, %Y').month
                    print('Parsed date:', parsed_date)
                except ValueError:
                    print('Unable to parse the input data. Please check the format.')

    # construct the date string in the desired format
    # date_str = f"{day}/{month}/{year}"
    date_str1 = f"{year}-{month}-{day}"

    # print the output date string
    print("date", date_str1) 
    return date_str1

def create_form_component(ent_type, field_name, field_value, day, month, year, unit, date_format):
    if ent_type == 'DATE' and unit is None and day is not None and month is not None:
        formio_formats = {
            'MM/DD/YYYY': 'MM/dd/yyyy',
            'DD/MM/YYYY': 'dd/MM/yyyy',
            'YYYY/MM/DD': 'yyyy/MM/dd',
            'Month DD, YYYY': 'MMMM dd, yyyy',
            'DD Month, YYYY': 'dd MMMM, yyyy',
            'YYYY-MM-DD': 'yyyy-MM-dd',
            'MM-DD-YYYY': 'MM-dd-yyyy',
        }
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'datetime',
            'label': field_name,
            'enableTime': False,
            'format': formio_formats[date_format],
            'defaultValue': f"{year}-{month}-{day}"
        }
    elif ent_type == 'DATE' and unit is not None :
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'textfield',
            'label': field_name,
            'defaultValue': field_value
        }
    elif ent_type == 'BOOLEAN':
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'checkbox',
            'label': field_name,
            'defaultValue': field_value.lower() == 'true'
        }
    elif ent_type == 'STRING' and len(field_value.split()) > 1:
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'textfield',
            'label': field_name,
            'defaultValue': field_value
        }
    else:
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'textarea',
            'label': field_name,
            'defaultValue': field_value
        }
    return component

def extract_converted_data(data, field_arr, width, height, date_format):
    converted_list = []
    input_result = data.get("results")
    for item in input_result:
        extractions = item.get("extractions") or []
        field_id = item.get("field_id")
        for index, extracted_data in enumerate(extractions, start=0):
            converted_data = {}
            converted_list.append(converted_data)
            converted_data["id"] = f"{field_id}-{index}"
            date_detail = extracted_data.get("dates") or []
            duration = extracted_data.get("durations") or []
            unit=None
            day=None
            month=None
            year=None
            if len(duration) > 0:
                unit = duration[0].get("unit")
            if len(date_detail) > 0:
                day = date_detail[0].get("day")
                month = date_detail[0].get("month")
                year = date_detail[0].get("year")
            converted_data["content"] = {
                "text": extracted_data.get("text") or "",
                "modified_by": "Zuva",
                "text_audit": []
            }
            defined_term = extracted_data.get("defined_term")
            if defined_term:
                # term = defined_term.get("term")
                spans = defined_term.get("spans", [])
                # extracted_data_text = term
            else:
                spans = extracted_data.get("spans", [])
                # extracted_data_text = extracted_data.get("text", "")
            # span =  extracted_data.get("spans")[0]
            span = spans[0]
            # span =  extracted_data.get("spans")[0]
            pagestart = span.get("pages").get("start")
            pageend = span.get("pages").get("end")
            converted_data["startpage"] = pagestart
            converted_data["endpage"] = pageend
            print("field_id", field_id)
            print("field_Arr",field_arr)
            comment_text = ComFieldId(field_id, field_arr)
            bbox = span.get("bboxes")
            brbox = span.get("bboxes")
            boundingRect = BoundingRect(brbox, pagestart, width, height)
            field_name = comment_text
            field_value = converted_data['content']['text']
            components = []
            doc = nlp(field_value)
            ent_type = doc.ents[0].label_ if doc.ents else 'string'
            format_mapping = {
                'MM/DD/YYYY': '%m/%d/%Y',
                'DD/MM/YYYY': '%d/%m/%Y',
                'YYYY/MM/DD': '%Y/%m/%d',
                'Month DD, YYYY': '%B %d, %Y',
                'DD Month, YYYY': '%d %B, %Y',
                'YYYY-MM-DD': '%Y-%m-%d',
                'MM-DD-YYYY': '%m-%d-%Y',
            }
            if ent_type == 'DATE':
                if day is not None and month is not None and year is not None:
                    day = str(day).zfill(2)
                    month = str(month).zfill(2)
                    date = f"{year}-{month}-{day}"
                    print("converted date", date)
                    if date_format not in format_mapping:
                        print("Invalid format choice.")
                    else:
                        try:
                            # Convert the original date to a datetime object
                            parsed_date = datetime.strptime(date, "%Y-%m-%d")

                            # Convert the datetime object to the user-chosen format
                            formatted_date = parsed_date.strftime(format_mapping[date_format])
                            print("formatted_date", formatted_date)
                            converted_data['content']['text'] = formatted_date
                        except ValueError as e:
                            # Handle the ValueError caused by an invalid date format
                            print("Error:", e)

            # Add a field to the form based on the data type
            component = create_form_component(ent_type, field_name, field_value, day, month, year, unit, date_format)
            components.append(component)

            form = {
                "display": "form",
                "components": components
            }
            # Output the form as JSON
            print("formio", json.dumps(form))

            converted_data["position"] = {
                "pageNumber": pagestart,
                "boundingRect": boundingRect,
                "rects": BoundstoRect(bbox, width, height),
                "form": form
            }

            converted_data["comment"] = {
                "text": comment_text,
                "emoji": "✔️"
            }
    return converted_list


def parseJsonFiles(new_name, name, field_arr, height, width, pdf_name, date_format):
    print("FilePath", new_name)
    print("FilePathName", name)
    with open(new_name) as json_fp:
        data = json.load(json_fp)

    converted_list = extract_converted_data(data, field_arr, width, height, date_format)
    folder = os.path.dirname(new_name)
    print("json path", folder)
    dest_dir = os.path.join(folder, "json")
    if not os.path.exists(dest_dir):
        os.mkdir(dest_dir)

    f = ProjectFile.objects.get(file_path=name)
    dest = f.viewer_path
    f.file_status = "Data Extracted"
    f.save()
    destination = os.path.join(CHANGE_DIR, dest)
    json_name = pdf_name +'.json'
    with open( os.path.join(dest_dir, json_name), "w", encoding="utf-16") as output_file:
        print("OUTPUT_FILE", output_file.name)
        src = output_file.name
        json.dump(converted_list, output_file)
    des = shutil.copy(src, destination)
    print("Destination path_pdf:", des)



