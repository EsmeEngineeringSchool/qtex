#!/usr/bin/env python3
import os
import sys
import html
import requests
import argparse
from lxml import etree
#--------------------------------------------------------------------------------------------------
#  Les tags à traduire
#--------------------------------------------------------------------------------------------------
# les tags liées à toutes les questions
question_tags=["//name/text","//questiontext/text"]
# les tags de catégorie à traduire
category_tags=["//category/text"]
# d'autres tags à traduire
general_feedback = ["//generalfeedback/text"]
# les tags de feedbacks partiels 
partial_feedbacks=["//correctfeedback/text",
                   "//partiallycorrectfeedback/text",
                   "//incorrectfeedback/text"]
# les tags qui ont des CDATA
with_cdata=["//questiontext/text","//answer/text"]

# dictionnaire qui regroupe les tags par type
tags_a_traduire_par_type={\
                          "description" : question_tags + general_feedback,
                          "essay"       : question_tags,
                          "coderunner"  : question_tags + general_feedback,
                          "matching"    : question_tags + general_feedback + partial_feedbacks,
                          "multichoice" : question_tags + general_feedback + partial_feedbacks,
                          "shortanswer" : question_tags + general_feedback + partial_feedbacks,
                          "shortanswerwiris" : question_tags + general_feedback,
                          "numerical"   : question_tags + general_feedback,
                          "truefalse"   : question_tags + general_feedback,
                          "stack"       : question_tags + general_feedback,
                          "category"    : category_tags }
ENGINES=["google_trans","google_cloud","libretranslate"]
#--------------------------------------------------------------------------------------------------
# choisir parmi les 'engines' disponible pour la traduction
def translate_text(source,target,text,engine):
    match engine :
        case "google_cloud" :
            return translate_text_google_cloud(source,target,text)
        case "libretranslate" : 
            return translate_text_libretranslate(source,target,text)
        case "google_trans" :
            return translate_text_google_trans(source,target,text)
#--------------------------------------------------------------------------------------------------
# google trans free
def translate_text_google_trans(source, target, text):
    import asyncio
    from googletrans import Translator

    async def TranslateText():
        async with Translator() as translator:
            result = await translator.translate(text, src=source, dest=target)
        return result.text
    return asyncio.run(TranslateText())
#--------------------------------------------------------------------------------------------------
# requete en local avec translate
def translate_text_libretranslate(source,target,text,url="http://localhost:5000/translate"):
    data = {
    "q": text,
    "source": source,
    "format": "text",
    "target": target}
    response = requests.post(url, data=data)
    response.raise_for_status()
    return response.json()["translatedText"]
#--------------------------------------------------------------------------------------------------
def translate_text_google_cloud(source: str, target: str, text: str) -> str:
    """Translates text into the target language.
    Source and target must be ISO 639-1 language codes.
    See https://g.co/cloud/translate/v2/translate-reference#supported_languages
    """
    from google.cloud import translate_v2 as translate
    translate_client = translate.Client()
    if isinstance(text, bytes):
        text = text.decode("utf-8")
    result = translate_client.translate(text, source_language=source,
                                        target_language=target, format_="html")
    return html.unescape(result["translatedText"])
#--------------------------------------------------------------------------------------------------
def translate_xml(infile,outfile,source,target,engine,tags_config,parser):
    tags_a_traduire={}
    string_translated_once={}
    for qtype,base_tags in tags_a_traduire_par_type.items() :
        # copie : ne pas modifier les listes partagées entre types
        tags_a_traduire[qtype]=list(base_tags) + tags_config["translate"]
        for tag in tags_a_traduire[qtype] :
            string_translated_once[tag]=None

    print(f"{infile} -> {outfile}",file=sys.stderr)
    tree = etree.parse(infile, parser)
    root = tree.getroot()
    # parcourir toutes les questions
    k=0
    for question in root.findall(".//question"):
        k+=1
        qtype = question.get("type")
        # tag par type 
        # type absent du dictionnaire : balises communes à toutes les questions
        tags = tags_a_traduire.get(qtype, question_tags + general_feedback + tags_config["translate"])
        for tag in tags :
            for t in question.xpath(tag.lstrip('/')):
                if tag not in tags_config["translate_once"] or string_translated_once[tag] is None :
                    if t.text:
                        translated=translate_text(source,target,t.text,engine)
                        t.text = etree.CDATA(translated) if tag in with_cdata else translated
                        string_translated_once[tag]=translated
                        print(f"q.{k} {qtype} {tag.lstrip('/')} translated -> {translated[:50]}",end='')
                        if len(translated) > 50 : print("...",end="")
                        print()
                else:
                    if t.text:
                        t.text = string_translated_once[tag]
                        print(f"q.{k} {qtype} {tag.lstrip('/')} already translated -> {string_translated_once[tag][:50]}",end='')
                        if len(string_translated_once[tag]) > 50 : print("...",end='')
                        print()

    tree.write(outfile, encoding="UTF-8", xml_declaration=True, pretty_print=False)
#--------------------------------------------------------------------------------------------------
# lecture du fichier de configuration 
# # [translate]
#   //tag1
#   //tag2
#
# # [translate_once]
#   //tagA
#   //tagB
def load_tag_config(configfile):
    config = {"translate": [], "translate_once": []}
    current_section = None
    if configfile is None : return config 
    # lecture ligne par ligne
    for line in configfile:
        line = line.strip()

        # si une ligne de commentaire et pas une ligne de section
        if not line or line.startswith("#") and not line.startswith("# ["): continue

        # si une ligne de section on définit current_section 
        if line.startswith("# [") and line.endswith("]"):
            current_section = line[3:-1].strip()
            continue
        # si pas dans une section -> erreur
        if current_section is None:
            raise ValueError(f"Ligne hors section détectée : {line}")
        else:
            config[current_section].append(line)

    return config
#--------------------------------------------------------------------------------------------------
class CustomFormatter(argparse.RawDescriptionHelpFormatter,argparse.HelpFormatter):
    def __init__(self, prog):
        super().__init__(prog, max_help_position=40)

def parsing_command_line():
    parser = argparse.ArgumentParser(
            description="xml2xml : Traduction automatique d'un fichier XML Moodle\n"
                        "en ciblant des balises spécifiques selon le type de question.",
            formatter_class=CustomFormatter)
    parser.add_argument('input', help='fichier XML Moodle à traduire')
    parser.add_argument('-o','--output', default=None,
                        help='fichier de sortie (défaut : <input>_<target>.xml)')
    parser.add_argument('-t','--target', default='en',
                        help='langue cible de la traduction : en, pt, es (défaut : en)')
    parser.add_argument('-s','--source', default='fr',
                        help='langue source de la traduction (défaut : fr)')
    parser.add_argument('-e','--engine', choices=ENGINES, default='google_trans',
                        help='moteur de traduction (défaut : google_trans)')
    parser.add_argument('-c','--config', type=argparse.FileType('r'),
                        help='fichier de configuration des tags')
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        parser.error(f"fichier d'entrée introuvable : {args.input}")
    if args.output is None:
        base, ext = os.path.splitext(args.input)
        args.output = f"{base}_{args.target}{ext or '.xml'}"
    outdir = os.path.dirname(args.output)
    if outdir and not os.path.isdir(outdir):
        parser.error(f"le dossier de sortie n'existe pas : {outdir}")
    if os.path.abspath(args.output) == os.path.abspath(args.input):
        parser.error("le fichier de sortie doit différer du fichier d'entrée")
    return args
#--------------------------------------------------------------------------------------------------
def main():
    args = parsing_command_line()
    tags_from_config_file = load_tag_config(args.config)
    parser = etree.XMLParser(strip_cdata=False, remove_comments=False)
    print(f"translate engine {args.engine}")
    translate_xml(args.input, args.output, source=args.source, target=args.target,
                  engine=args.engine, tags_config=tags_from_config_file, parser=parser)

if __name__ == "__main__":
    main()
