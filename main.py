#importation des modules
import re
import base64
import mimetypes
import os
from google import genai
from google.genai import types
from googleapiclient.discovery import build
from urllib.parse import urlparse, parse_qs

#importation des cles API
os.environ["YOUTUBE_API_KEY"] ="AIzaSyBx-Dr2ttZjd2UQNsVnjC1Xel6ZlpHNNx8"
os.environ["GEMINI_API_KEY"] = "AIzaSyDYTCYHVO4qwClwYRKNtNyckw-ZKN0eurk"


#recuperarion de l'id de la vidéo
def search_video(title):
    api_key = os.environ.get("YOUTUBE_API_KEY")
    youtube = build("youtube", "v3", developerKey=api_key)
    request=youtube.search().list(q=title,part="snippet",type="video",maxResults=1)
    reponse=request.execute()
    if not reponse["items"]:
        return None,None
    video_id=reponse["items"][0]["id"]["videoId"]
    video_title=reponse["items"][0]["snippet"]["title"]
    return video_id,video_title

 #recuperation des commentaires
def search_comments(video_id, max_comments=50):
    api_key = os.environ.get("YOUTUBE_API_KEY")
    youtube = build("youtube", "v3", developerKey=api_key)

    commentaires = []
    request = youtube.commentThreads().list(
        part="snippet",
        videoId=video_id,
        maxResults=50,
        textFormat="plainText"
    )

    while request and len(commentaires) < max_comments:
        response = request.execute()
        for item in response.get("items", []):
            commentaire = item["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
            commentaires.append(commentaire)
        request = youtube.commentThreads().list_next(request, response)

    return commentaires[:max_comments]

#creation du prompt pour gemini
def question(commentaires,id_video):
    video_url=f"htpps://www.youtube.com.watch?v={id_video}"
    comments_text = "\n---\n".join(commentaires)
    prompt = f"""Analyse ces commentaires YouTube et retourne uniquement un JSON avec les cles :
    - summary : resume court
    - sentiment : positif, negatif ou mixte
    - toxicity : oui/non
    - viewer_opinion : ce que pensent les spectateurs
    - suggested_tags : hashtags possibles
    - controversial : oui/non
    -video_url : {video_url}

    Commentaires :
    {comments_text}
    """
    return prompt


def save_binary_file(file_name, data):
    f = open(file_name, "wb")
    f.write(data)
    f.close()
    print(f"File saved to to: {file_name}")

def generate(prompt_text):
    client = genai.Client(
        api_key=os.environ.get("GEMINI_API_KEY"),
    )

    model = "gemini-2.5-flash"
    contents = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(text=prompt_text),
            ],
        )
    ]
    generate_content_config = types.GenerateContentConfig(
        response_modalities=["TEXT"]
    )

    file_index = 0
    for chunk in client.models.generate_content_stream(
        model=model,
        contents=contents,
        config=generate_content_config,
    ):
        if (
            chunk.candidates is None
            or chunk.candidates[0].content is None
            or chunk.candidates[0].content.parts is None
        ):
            continue
        if chunk.candidates[0].content.parts[0].inline_data and chunk.candidates[0].content.parts[0].inline_data.data:
            file_name = f"ENTER_FILE_NAME_{file_index}"
            file_index += 1
            inline_data = chunk.candidates[0].content.parts[0].inline_data
            data_buffer = inline_data.data
            file_extension = mimetypes.guess_extension(inline_data.mime_type)
            save_binary_file(f"{file_name}{file_extension}", data_buffer)
        else:
            print(chunk.text)

if __name__ == "__main__":
    titre_video=input("Entrer le nom de la vidéo  ")
    video_id,titre=search_video(titre_video)
    if not video_id :
        print("Vidéo introuvable")
    else :
        print("Vidéo trouvé ")
    commentaires=search_comments(video_id,max_comments=50)
    print(f"récupéré : {len(commentaires)} récupérés")
    prompt=question(commentaires,video_id)
    generate(prompt)
