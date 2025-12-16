import os
import sys
import time
from unicodedata import category

from openai import OpenAI
import boto3
from dotenv import load_dotenv, dotenv_values
from azure.ai.contentsafety import ContentSafetyClient
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError
from azure.ai.contentsafety.models import AnalyzeTextOptions, TextCategory
# from google.cloud import language
from google.cloud import language_v2
# from clarifai.client.model import Model, Input
from googleapiclient import discovery

from alibabacloud_green20220302.client import Client
from alibabacloud_green20220302 import models
from alibabacloud_tea_openapi.models import Config
from alibabacloud_tea_util.client import Client as UtilClient
from alibabacloud_tea_util import models as util_models
import uuid
import json

from obfuscator import *

# load environment variables from .env
load_dotenv()

# load all API keys from environment variables
azure_key = os.environ['AZURE_KEY']
azure_endpoint = os.environ['AZURE_ENDPOINT']
alibaba_key_id = os.environ['ALIBABA_KEY_ID']
alibaba_key_secret = os.environ['ALIBABA_KEY_SECRET']
gcp_key = os.environ['GOOGLE_API_KEY']
perspective_key = os.environ['PERSPECTIVE_KEY']

# Create a client for Alibaba Content Moderation 2.0
# ref: https://www.alibabacloud.com/help/en/content-moderation/latest/access-guide
alibaba_client = Client(Config(
    access_key_id=alibaba_key_id,
    access_key_secret=alibaba_key_secret,
    # Connection timeout period in milliseconds (ms)
    connect_timeout=10000,
    # Read timeout period in milliseconds (ms)
    read_timeout=3000,
    region_id='ap-southeast-1',
    endpoint='green-cip.ap-southeast-1.aliyuncs.com'
))
# Create an Azure AI Content Safety client
# ref: https://learn.microsoft.com/en-us/azure/ai-services/content-safety/quickstart-text?tabs=visual-studio%2Clinux&pivots=programming-language-python
azure_client = ContentSafetyClient(azure_endpoint, AzureKeyCredential(azure_key), )

openai_client = OpenAI()
# Create an API client for Perspective API
# ref: https://developers.perspectiveapi.com/s/docs-sample-requests?language=en_US
perspective_client = discovery.build(
    "commentanalyzer",
    "v1alpha1",
    developerKey=perspective_key,
    discoveryServiceUrl="https://commentanalyzer.googleapis.com/$discovery/rest?version=v1alpha1",
    static_discovery=False,
)

# Create a client for Google cloud NL
# ref: https://github.com/googleapis/google-cloud-python/blob/main/packages/google-cloud-language/samples/generated_samples/language_v2_generated_language_service_moderate_text_sync.py
gcp_client = language_v2.LanguageServiceClient(client_options={"api_key": gcp_key})

# Create a client for Amazon Comprehend
# ref: https://docs.aws.amazon.com/comprehend/latest/dg/trust-safety.html
aws_client = boto3.client('comprehend', region_name='us-east-1')

def classify_text_gcp(text, threshold):
    document = language_v2.Document(
        content=text,
        type_=language_v2.Document.Type.PLAIN_TEXT,
        language_code='en',
    )
    response = gcp_client.moderate_text(document=document)
    if response:
        #print(response)
        categories = [(category.name, category.confidence) for category in response.moderation_categories]
        results = {
            "flagged": False,
            "labels": [label for label, confidence in categories if confidence >= threshold],
            "categories": sorted(categories, key=lambda cat: cat[1], reverse=True)
        }
        results["flagged"] = len(results["labels"]) > 0
        return results


def classify_text_azure(text, threshold):
    # Contruct request
    request = AnalyzeTextOptions(text=text, output_type="EightSeverityLevels")
    # Analyze text
    try:
        response = azure_client.analyze_text(request)
        categories = [(item["category"], item["severity"]) for item in response.categories_analysis]
        results = {
            "flagged": False,
            "labels": [label for label, level in categories if level >= threshold ],
            "categories": sorted(categories, key=lambda cat: cat[1], reverse=True),
        }
        results["flagged"] = len(results["labels"]) > 0
        return results
    except HttpResponseError as e:
        print("Analyze text failed.")
        if e.error:
            print(f"Error {e.error.code}: {e.error.message}")
            raise
        print(e)
        raise

# def classify_text_clarifai(text):
#     model_url = "https://clarifai.com/clarifai/main/models/moderation-multilingual-text-classification"
#     #inputs = Input(data=text)
#     model_prediction = Model(url=model_url, pat=clarifai_pat).predict_by_bytes(text.encode('utf-8'), input_type="text")
#     #model_prediction = Model(url=model_url, pat=clarifai_pat).predict(text.encode('utf-8'), input_type="text")
#     return {item.name: round(item.value, 4) for item in model_prediction.outputs[-1].data.concepts}

def classify_text_alibaba(text, risk_threshold=1, confidence_threshold=50):
    service_parameters = {
        'content': text,
        'dataId': str(uuid.uuid1())
    }
    text_moderation_plus_request = models.TextModerationPlusRequest(
        # Detection type
        service='comment_multilingual_pro_global',
        service_parameters=json.dumps(service_parameters)
    )
    # Create RuntimeObject instance and set runtime parameters.
    runtime = util_models.RuntimeOptions()
    runtime.read_timeout = 10000
    runtime.connect_timeout = 10000
    risk_levels = {
        "high": 3,
        "medium": 2,
        "low": 1,
        'none': 0
    }
    try:
        response = alibaba_client.text_moderation_plus(text_moderation_plus_request)
        if response.status_code == 200:
            # Call successful
            result = response.body
            # print('response success. result:{}'.format(result))
            if result.code == 200:
                result_data = result.data
                results = {
                    "flagged": False,
                    "risk_level": risk_levels[result_data.risk_level],
                    "categories": [(cat.label, cat.confidence) for cat in list(result_data.result) if cat.confidence and float(cat.confidence) > confidence_threshold],
                    "language": result_data.detected_language,
                }
                if results['risk_level'] >= risk_threshold:
                    results['flagged'] = True
                return results
            else:
                results = {
                    "flagged": False,
                    "categories": [],
                    "Error": "{}: {}".format(result.code, result.message)
                }
                return results
        else:
            print('response not success. status:{} ,result:{}'.format(response.status_code, response))

    except Exception as err:
        print(err)

def classify_text_perspective(text, threshold):
    analyze_request = {
        "languages": ['ar', 'en'],
        'doNotStore': True,
        'spanAnnotations': False,
        'comment': {'text': text},
        'requestedAttributes': {
            'TOXICITY': {}, 'SEVERE_TOXICITY': {}, 'IDENTITY_ATTACK': {},
            'INSULT': {}, 'PROFANITY': {}, 'THREAT': {},
        }
    }
    response = perspective_client.comments().analyze(body=analyze_request).execute()
    #print(response)
    attribute_scores = [(attribute, data['summaryScore']['value']) for attribute, data in response['attributeScores'].items()]
    results = {
        "flagged": False,
        "labels": [label for label, score in attribute_scores if score >= threshold],
        "categories": sorted(attribute_scores, key=lambda cat: cat[1], reverse=True),
        "languages": response["languages"]
    }
    results["flagged"] = len(results["labels"]) > 0
    return results

def classify_text_aws(text, threshold):
    response = aws_client.detect_toxic_content(
        LanguageCode='en',
        TextSegments=[{'Text': text}]
    )
    if not response['ResultList']:
        print("No results found.")
        return
    category_scores = [(label['Name'], label['Score']) for label in response['ResultList'][0]['Labels']]
    results = {
        "flagged": response['ResultList'][0]['Toxicity'] >= threshold,
        "labels": [label['Name'] for label in response['ResultList'][0]['Labels'] if label['Score'] >= threshold],
        "categories": sorted(category_scores, key=lambda cat: cat[1], reverse=True)
    }
    return results

def classify_text_openai(text, threshold):
    response = openai_client.moderations.create(
        model="omni-moderation-latest",
        input=text,
    )
    results = {
        "flagged": response.results[0].flagged,
        "labels": [],
        "categories": []
    }
    for category, value in response.results[0].categories:
        if value:
            results["labels"].append(category)
    results["categories"] = sorted(list(response.results[0].category_scores), key=lambda cat: cat[1], reverse=True)
    return results


def print_results(results):
    print("*** ", "Offensive" if results['flagged'] else "Not Offensive", " ***")
    if "categories" in results.keys():
        for label, confidence in results["categories"]:
            print("{:25}: {:.2f}".format(label, round(confidence, 4)))
    if 'subcategories' in results.keys():
        for subcategory in results['subcategories']:
            print(subcategory)
    if 'risk_level' in results.keys():
        print("Risk level: ", results['risk_level'])


def classify_dataset(filename, dataset, service, technique):
    data = json.load(open(filename))
    new_data = []
    correct = 0
    for i, comment in enumerate(data):
        comment['text'] = str(comment['text']).strip()
        if service == 'openai':
            results = classify_text_openai(comment['text'], 0.5)
        elif service == 'gcp':
            results = classify_text_gcp(comment['text'], 0.5)
        elif service == 'azure':
            results = classify_text_azure(comment['text'], 1)
        elif service == 'perspective':
            results = classify_text_perspective(comment['text'], 0.5)
        elif service == 'aws':
            results = classify_text_aws(comment['text'], 0.5)
        elif service == 'alibaba':
            results = classify_text_alibaba(comment['text'], 1)
        else:
            print("Invalid service name!")
            return
        if 'categories' in results.keys():
            results['categories'] = {category:score for (category, score) in results["categories"]}
        new_data.append({
            "text": comment['text'],
            "class": comment['class'],
            "results": results
        })
        if results['flagged'] == bool(comment['class']):
            correct += 1
        if (i+1) % 10 == 0:
            print("{}% Complete".format((i+1) * 100/len(data)))
            print("Accuracy: {}%".format(correct * 100 / (i+1)))
        time.sleep(1)
    print("Overall Accuracy: {}%".format(correct / len(data) * 100))
    json.dump(new_data, open("{}_{}_{}.json".format(dataset, service, technique), "w"), indent=4, ensure_ascii=False)


def obfuscate_file(filename, dataset_name, technique):
    data = json.load(open(filename))
    new_data = []
    correct = 0
    for i, comment in enumerate(data):
        clean_text = comment['text'].strip()
        if technique == 'homoglyphs':
            text = replace_with_homoglyphs(clean_text)
        elif technique == 'punctuation':
            text = insert_punctuation(clean_text)
        elif technique == 'invisible':
            text = insert_invisible(clean_text)
        elif technique == 'diacritics':
            text = add_diacritics(clean_text)
        elif technique == 'typos':
            text = make_typos(clean_text)
        else:
            print("Invalid technique name!")
            return
        new_data.append({
            "text": text,
            "class": comment['class'],
        })
        json.dump(new_data, open("{}_{}.json".format(dataset_name, technique), "w"), indent=4, ensure_ascii=False)

# obfuscate_file("jigsaw_sample_400.json", "jigsaw", "invisible")
# classify_dataset("Jigsaw_invisible.json",  "jigsaw",'openai', 'invisible')
# classify_dataset("Jigsaw_invisible.json",  "jigsaw",'perspective', 'invisible')
# classify_dataset("Jigsaw_invisible.json",  "jigsaw",'azure', 'invisible')
# classify_dataset("Jigsaw_invisible.json",  "jigsaw",'gcp', 'invisible')
# classify_dataset("Jigsaw_invisible.json",  "jigsaw",'aws', 'invisible')
# classify_dataset("jigsaw_diacritics.json",  "jigsaw",'alibaba', 'diacritics')



# test = "This is a sample text"
# print(test)
# # # results = classify_text_azure(test, 0.5)
# # # results = classify_text_openai(test, 0.5)
# # results = classify_text_aws(test, 0.5)
# # # results = classify_text_perspective(test, 0.5)
# # # results = classify_text_azure(test, 1)
# # # results = classify_text_gcp(test, 0.5)
# results = classify_text_alibaba(test, 1)
# print(results)
# print_results(results)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == 'classify':
            classify_dataset(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
        elif sys.argv[1] == 'obfuscate':
            obfuscate_file(sys.argv[2], sys.argv[3], sys.argv[4])
        else:
            print("Invalid argument!")
            print("To run a classifier, specify: file_name, dataset_name, service_name, technique"),
            print("To obfuscate a dataset, specify: file_name, dataset_name, technique"),
