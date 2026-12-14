import requests
import os
from dotenv import load_dotenv

load_dotenv()

# def translator(payload: str):
#     url = "https://multi-format-ai-translator-the-most-complete.p.rapidapi.com/translate"
#     api_key = os.environ.get("RAPID_API_KEY")

#     headers = {
#         "X-RapidAPI-Key" : os.getenv("RAPID_API_KEY"),
#         "X-RapidAPI-Host" : "multi-format-ai-translator-the-most-complete.p.rapidapi.com",
#         "Content-Type" : "text/plain"
#     }

#     query = {
#         "source" : "hi" ,
#         "target" : "en"
#     }

#     payload = payload

#     response = requests.post(url=url , headers=headers , data=payload , params=query)
#     data = response.json()

#     print(data)


# text = """आचार्य विनोबा भावे’ का जन्म 11 सितंबर, 1895 को कोलाबा, महाराष्ट्र में हुआ था। उनका पूरा नाम विनायक राव भावे था। उनके पिता का नाम नरहरि शंभू राव था। उनकी माता का नाम रुक्मिणी देवी था। 

# विनोबा भावे की प्रारंभिक शिक्षा बड़ौदा में हुई थी। बाद में, उन्होंने वाराणसी में अध्ययन किया। वह मुख्य रूप से दार्शनिक साहित्य में रुचि रखते थे। पश्चात में वह साबरमती आश्रम में शामिल हो गए और महात्मा गांधी के सबसे करीबी सहयोगियों में से एक बन गए। 

# विनोबा भावे एक महान स्वतंत्रता सेनानी थे। वह 'नागपुर नमक सत्याग्रह', 'दांडी मार्च' और केरल में 'मंदिर प्रवेश आंदोलन' में सक्रिय रूप से शामिल थे। उन्हें गांधी जी द्वारा व्यक्तिगत सविनय अवज्ञा आंदोलन के लिए पहला सत्याग्रही चुना गया था। 

# विनोबा भावे का 15 नवंबर 1982 को 87 वर्ष की आयु में निधन हो गया। वह एक आध्यात्मिक दूरदर्शी व्यक्ति थे।  उन्हें 'भूदान आंदोलन' के लिए विशेष रूप से जाना जाता है। उन्होंने 'सर्वोदय आंदोलन' का भी नेतृत्व किया। अहिंसा आंदोलन के इतिहास में उनका योगदान अति महत्वपूर्ण रहा है। """

# answer = translator(
#     payload=text
# )

# print(answer)

def fetch_yt_transcript(
        video_url : str,
        include_timestamp : bool = False
) -> dict :
    API_URL = 'https://transcriptapi.com/api/v2/youtube/transcript'

    api_key = os.environ.get("TRANSCRIPT_API_KEY")

    params = {
        "video_url" : video_url,
        "include_timestamp" : False,
        "format" : "text"
    }

    response = requests.get(
        API_URL,
        params=params,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()
    if data["language"] == "hi":
        print("Hindi transcriptt")

answer = fetch_yt_transcript(video_url='JdDoMi_vqbM' , include_timestamp=False)
