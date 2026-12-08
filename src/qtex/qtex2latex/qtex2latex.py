#!/usr/bin/env python3
import sys
import os
import argparse
import re
import random
from qtex.common.lib_qtex import readqtex
from qtex.common.qtex_parser import ParseError
# -----------------------------------------------------------------
# join lines d'une liste
# -----------------------------------------------------------------
def concatenate(lines): return "".join(lines)
# -----------------------------------------------------------------
# applique \n à un ensemble de chaines dans une liste
# -----------------------------------------------------------------
def newlines(lines): return "\n".join(lines)
# -----------------------------------------------------------------
def newline(size="0.2cm"):
    if len(size) :
        return f"\\\\[{size}]\n"
    else:
        return f"\n"
# -----------------------------------------------------------------
# retourne \begin{env}[options]
# -----------------------------------------------------------------
def begin(env,options="",arguments=None):
    out=["\\begin{"f"{env}""}"]
    if len(options): out+=[f"[{options}]"]
    if arguments is not None: out+=[f"{{{arguments}}}"]
    return concatenate(out)
# -----------------------------------------------------------------
# retourne \end{env}
# -----------------------------------------------------------------
def end(env):
    return "\\end{"f"{env}""}"
# -----------------------------------------------------------------
# \macro[options]{value} (if semicolon=False,braces=True) 
# \macro[options] value;  (if semicolon=True,braces=False) 
# -----------------------------------------------------------------
def macro(name,value="",options=""):
    out=[f"\\{name}"]
    if len(options) : out+=["["f"{options}""]"]
    if len(value)   : out+=[f"{{{value}}}"]
    return concatenate(out)
# ------------------------------------------------------------------------------
# \draw[options] path ;
def tikz_draw(path, options=""):
    return f"{macro('draw',options=options)} {path};"
# ------------------------------------------------------------------------------
# \node[options] (name) at (pos) {content};
def tikz_node(name, pos="",content="", options=""):
    if len(pos) :
        return f"{macro('node', options=options)} ({name}) at ({pos}) {{{content}}};"
    else:
        return f"{macro('node', options=options)} ({name}) {{{content}}};"
# --------------------------------------------------------------------------
# \indent \textbf{A.} {\color{BrickRed} <réponse_incorrecte> \large\xmark}\newline
# \indent \textbf{B.} {\color{OliveGreen} <réponse_correcte< \large\cmark}\newline
def ans_to_latex(answ_text,answ_grad,answ_img,path,index,corrige=True):
    label=f"\\indent {macro('textbf',chr(index+65)+'.')}"
    grad=float(answ_grad)
    # si il n'y a pas d'image dans la réponse
    if not len(answ_img) :
        if corrige :
            color = "OliveGreen" if grad > 0 else "BrickRed"
            symbol = "\\large\\cmark" if grad > 0 else "\\large\\xmark"
            return f"{label} {{\\color{{{color}}} {answ_text} {symbol}}}\\newline"
        else:
            return f"{label} {answ_text}\\newline\\hfill"
    # s'il y a une image dans la réponse
    filepath_img,w_img,h_img = answ_img.split(" ")
    filepath_img = path+filepath_img
    img_code = f"{macro('includegraphics')}[width=0.5\\linewidth]{{{filepath_img}}}"
    if corrige and grad > 0. : 
        img_code = f"{macro('fbox')}{{{img_code}}}"
    return f"{label} {img_code}"
# --------------------------------------------------------------------------
# couleurs des bonnes / mauvaises réponses dans les frames (option --couleurs)
COULEURS_FRAME = ["OliveGreen", "BrickRed"]
def ans_to_frame(answ_text,answ_grad,answ_img,path,index,corrige=True,reveler=False):
    grad = float(answ_grad)
    color = COULEURS_FRAME[0] if grad > 0 else COULEURS_FRAME[1]
    symbol = "\\cmark" if grad > 0 else "\\xmark"
    if answ_img:
        # séparer nom fichier, largeur, hauteur
        filepath_img, w_img, h_img = answ_img.split(" ")
        filepath_img = path + filepath_img
        content = f"\\includegraphics[width=0.5\\linewidth]{{{filepath_img}}}"
    else:
        content = answ_text
    if reveler :
        # énoncé sur le 1er transparent, correction révélée au 2e (diapositives de cours)
        return f"\\item \\color<2->{{{color}}}{{{content}}}\\only<2->{{~{symbol}}}"
    if corrige :
        return f"\\item \\color{{{color}}}{{{content}}}{{~{symbol}}}"
    else:
        return f"\\item {{{content}}}"
# --------------------------------------------------------------------------
def ans_to_amc(answ_text,answ_img,path):
    if not len(answ_img) :
        return f"{answ_text}"
    # même rendu que ans_to_latex : "<fichier> <largeur> <hauteur>"
    filepath_img = path + answ_img.split(" ")[0]
    return f"\\includegraphics[width=0.5\\linewidth]{{{filepath_img}}}"
# --------------------------------------------------------------------------
def write_question_latex(info,outfile):
    if len(info["EXTRA_Q_LONG"]) :
        outfile.write(macro("question",info["Q"])+newline(""))
        outfile.write(info["EXTRA_Q_LONG"]+newline(""))
    else:
        outfile.write(macro("question",info["Q"])+newline())
# --------------------------------------------------------------------------
def description_to_latex(info,outfile):
    outfile.write(info["Q"]+newline(""))
# --------------------------------------------------------------------------
def multichoice_to_latex(info,outfile,corrige=True,shuffle=[0,1,2,3]):
    write_question_latex(info,outfile)
    answ=list(zip(info['ANSW_TEXT'],info['ANSW_GRAD'],info['ANSW_IMG']))
    answ=[answ[i] for i in shuffle]
    for k, (answ_txt,answ_grad,answ_img) in enumerate(answ):
        outfile.write(ans_to_latex(answ_txt,answ_grad,answ_img,info['PATH'],k,corrige=corrige)+newline(""))
#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
#\begin{frame}
#    \frametitle{Quiz}
#    \begin{blockWooclap}[Cours03]
#    \emph{<QUES>}
#    \begin{itemize}
#        \item \color<2->{BrickRed}{<reponse1_incorrecte>}\only<2->{~\xmark}
#        \item \color<2->{BrickRed}{<reponse2_incorrecte>}\only<2->{~\xmark}
#        \item \color<2->{OliveGreen}{<reponse3_correcte>}\only<2->{~\cmark}
#        \item \color<2->{BrickRed}{<reponse4_incorrecte>}\only<2->{~\xmark}
#    \end{itemize}
#    \end{blockWooclap}
#\end{frame}
#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
def multichoice_to_frame(info,outfile,**kwargs):
    wooclap=kwargs.get("wooclap_name","")
    corrige=kwargs.get("corrige",True)
    reveler=kwargs.get("reveler",False)
    shuffle=kwargs.get("shuffle",[0,1,2,3])
    out=[begin("frame")]
    if len(wooclap) :
        out+=[begin("blockWooclap",options=wooclap)]
    else:
        out+=[begin("blockQues")]
    out+=[macro("emph",info["Q"])]
    out+=[begin("itemize")]
    answ=list(zip(info['ANSW_TEXT'],info['ANSW_GRAD'],info['ANSW_IMG']))
    answ=[answ[i] for i in shuffle]
    for k, (answ_txt,answ_grad,answ_img) in enumerate(answ):
        out+=[ans_to_frame(answ_txt,answ_grad,answ_img,info['PATH'],k,corrige=corrige,reveler=reveler)]
    out+=[end("itemize")]
    if len(wooclap) : 
        out+=[end("blockWooclap")]
    else:
        out+=[end("blockQues")]
    out+=[end("frame")]
    outfile.write(newlines(out))
#% --- BANQUE DE QUESTIONS ---
#\element{algebre}{
#  \begin{question}{q-matrice}
#    Soit $A$ une matrice carrée. Que vaut $\det(I)$ ?
#    \begin{choices}
#      \correctchoice{1}
#      \wrongchoice{0}
#      \wrongchoice{$-1$}
#    \end{choices}
#  \end{question}
#}
def multichoice_to_amc(info,outfile,**kwargs):
    shuffle=kwargs.get("shuffle",[0,1,2,3])
    out=[]
    answ=list(zip(info['ANSW_TEXT'],info['ANSW_GRAD'],info['ANSW_IMG']))
    ismult= sum(float(x) > 0 for x in info['ANSW_GRAD'] ) > 1
    if ismult :
        out+=[begin("questionmult",arguments=info["ID"].replace("_",""))]
    else:
        out+=[begin("question",arguments=info["ID"].replace("_",""))]
    if len(info["EXTRA_Q_LONG"]) :
        out+=[info["EXTRA_Q_LONG"]]
    else:
        out+=[info["Q"]]
    out+=[begin("choices")]
    #random.shuffle(answ)
    answ=[answ[i] for i in shuffle]
    for k, (answ_txt,answ_grad,answ_img) in enumerate(answ):
        if float(answ_grad) > 0.0 :
            out+=[macro("correctchoice",ans_to_amc(answ_txt,answ_img,info['PATH']))]
        else:
            out+=[macro("wrongchoice",ans_to_amc(answ_txt,answ_img,info['PATH']))]
    out+=[end("choices")]
    if ismult :
        out+=[end("questionmult")]
    else:
        out+=[end("question")]
    outfile.write(newlines(out))
# --------------------------------------------------------------------------
def tikz_matching(k, subq, answ_text, gw=80, dw=80):
    if k == 0:
        label_tmp=f"{macro('textbf', chr(65+k)+'.')} {subq}"
        node_a = tikz_node(name="a1",pos="0,0",content=label_tmp,options=f"text width={gw}mm,align=left")
        node_b = tikz_node(name="b1", pos="$(a1.east)+(1,0)$", content="")
        node_c = tikz_node(name="c1", pos="$(b1.east)+(2,0)$", content="")
        draw_b = tikz_draw("(b1) circle(0.5ex)", options="thick,outer sep=8mm")
        draw_c = tikz_draw("(c1) circle(0.5ex)", options="thick,outer sep=8mm")
        label_tmp = f"{macro('textbf', str(k+1)+'.')} {answ_text}"
        node_d = tikz_node(name="d1",pos="$(c1.east)+(6,0)$",content=label_tmp,options=f"text width={dw}mm,align=right")
    else:
        # k > 0 : positions relatives aux nœuds précédents
        label_tmp = f"{macro('textbf', chr(65+k)+'.')} {subq}"
        node_a = tikz_node(name=f"a{k+1}",options=f"below=0.75cm of a{k}.center,anchor=center,text width={gw}mm,align=left",
                           content=label_tmp)
        node_b = tikz_node(name=f"b{k+1}",options=f"below=0.75cm of b{k}.center,anchor=center",content="")
        node_c = tikz_node(name=f"c{k+1}",options=f"below=0.75cm of c{k}.center,anchor=center",content="")
        draw_b = tikz_draw(f"(b{k+1}) circle(0.5ex)", options="thick,outer sep=8mm")
        draw_c = tikz_draw(f"(c{k+1}) circle(0.5ex)", options="thick,outer sep=8mm")
        label_tmp = f"{macro('textbf', str(k+1)+'.')} {answ_text}"
        node_d = tikz_node(name=f"d{k+1}",options=f"below=0.75cm of d{k}.center,anchor=center,text width={dw}mm,align=right",
                           content=label_tmp)
    return newlines([node_a, node_b, node_c, draw_b, draw_c, node_d])
# --------------------------------------------------------------------------
def tikz_relie(indices):
    # relie toutes les sous questions à leurs réponses
    return "\n".join([ f"{macro('draw')}[very thick] (b{k+1}) -- (c{i+1});" for k,i in enumerate(indices)])
# --------------------------------------------------------------------------
# Appariement : AMC n'a pas de type « appariement ». Chaque sous-question devient
# une question AMC dont les choix sont les numéros des réponses (même ordre pour
# toutes, [o] : AMC ne les mélange pas). Toutes ces questions sont écrites dans le
# même \element par l'appelant : elles restent donc ensemble et dans l'ordre.
#   <énoncé>
#   1. <réponse 1>   2. <réponse 2> ...
#   \begin{question}{<id>A} A. <sous-question 1>
#     \begin{choiceshoriz}[o] \wrongchoice{1} \correctchoice{2} ... \end{choiceshoriz}
#   \end{question}
#   ...
def matching_to_amc(info,outfile,**kwargs):
    shuffle=kwargs.get("shuffle",list(range(len(info['ANSW_TEXT']))))
    n=min(len(info['SUB_Q']),len(info['ANSW_TEXT']))
    # réponses dans l'ordre mélangé ; position[i] = numéro (à partir de 0) de la réponse i
    ordre=[i for i in shuffle if i < len(info['ANSW_TEXT'])]
    ordre+=[i for i in range(len(info['ANSW_TEXT'])) if i not in ordre]
    position={i:k for k,i in enumerate(ordre)}
    ident=info["ID"].replace("_","")
    out=[info["Q"]]
    if len(info["EXTRA_Q_LONG"]) : out+=[info["EXTRA_Q_LONG"]]
    out+=[macro("par")]
    out+=[begin("enumerate")]
    out+=[f"{macro('item')} {info['ANSW_TEXT'][i]}" for i in ordre]
    out+=[end("enumerate")]
    for k in range(n):
        lettre=chr(65+k)
        out+=[begin("question",arguments=f"{ident}{lettre}")]
        out+=[f"{macro('textbf',lettre+'.')} {info['SUB_Q'][k]}"]
        out+=[begin("choiceshoriz",options="o")]
        for j in range(len(ordre)):
            out+=[macro("correctchoice" if j==position[k] else "wrongchoice",str(j+1))]
        out+=[end("choiceshoriz")]
        out+=[end("question")]
    outfile.write(newlines(out))
# --------------------------------------------------------------------------
# Réponse numérique : \AMCnumericChoices (l'étudiant code les chiffres).
# Entier ou décimal ; nombre de chiffres = au moins 2, pour ne pas révéler
# qu'une réponse n'a qu'un chiffre. Seule la première réponse notée est utilisée.
#   \begin{question}{<id>} <énoncé> \AMCnumericChoices{700}{digits=3,...} \end{question}
def numerical_to_amc(info,outfile,**kwargs):
    reponses=[t for t,g in zip(info['ANSW_TEXT'],info['ANSW_GRAD']) if float(g) > 0] or info['ANSW_TEXT']
    valeur=reponses[0].strip()
    try:
        float(valeur)
    except ValueError:
        raise SystemExit(f"{info['ID']} : réponse numérique invalide : {valeur!r}")
    signe = valeur.startswith("-")
    entier,_,decimales = valeur.lstrip("+-").partition(".")
    options=[f"digits={max(2,len(entier.lstrip('0')) or 1)}",
             f"decimals={len(decimales)}",
             f"sign={'true' if signe else 'false'}",
             "scoreexact=1","scoreapprox=0"]
    # questionmult : AMC coche une case par chiffre (plusieurs « bonnes réponses »)
    out=[begin("questionmult",arguments=info["ID"].replace("_",""))]
    out+=[info["Q"]]
    if len(info["EXTRA_Q_LONG"]) : out+=[info["EXTRA_Q_LONG"]]
    out+=[macro("AMCnumericChoices",valeur)+"{"+",".join(options)+"}"]
    out+=[end("questionmult")]
    outfile.write(newlines(out))
# --------------------------------------------------------------------------
def matching_to_latex(info,outfile,corrige=True,shuffle=[0,1,2,3]):
    write_question_latex(info,outfile)
    outfile.write(macro('indent')+macro('resizebox',r'\linewidth')+'{!}{%'+newline())
    outfile.write(begin("tikzpicture"))
    maxwidth_sub_q, maxwidth_answ_text = (max(map(len,info['SUB_Q']))+8)*1.51323 , (max(map(len,info['ANSW_TEXT']))+8)*1.51323
    indices=[k for k in range(len(info['SUB_Q']))]
    shuff=list(zip(info['ANSW_TEXT'],indices))
    shuff=[shuff[i] for i in shuffle]
    shuff_answ_text,indices=zip(*shuff)
    for k,(subq,answ_text) in enumerate(zip(info['SUB_Q'],shuff_answ_text)) :
        outfile.write(tikz_matching(k,subq,answ_text,gw=maxwidth_sub_q,dw=maxwidth_answ_text))
    if corrige: 
        relie_indices = [indices.index(k) for k in range(len(indices))]
        outfile.write(tikz_relie(relie_indices))
    outfile.write(end("tikzpicture"))
    outfile.write('}')
# --------------------------------------------------------------------------
def matching_to_frame(info,outfile,**kwargs):
    wooclap=kwargs.get("wooclap_name","")
    corrige=kwargs.get("corrige",True)
    reveler=kwargs.get("reveler",False)
    shuffle=kwargs.get("shuffle",[0,1,2,3])
    out=[begin("frame")]
    if len(wooclap) :
        out+=[begin("blockWooclap",options=wooclap)]
    else:
        out+=[begin("blockQues")]
    out+=[macro("emph",info["Q"])]
    maxwidth_sub_q, maxwidth_answ_text = (max(map(len,info['SUB_Q']))+8)*1.51323 , (max(map(len,info['ANSW_TEXT']))+8)*1.51323
    indices=[k for k in range(len(info['SUB_Q']))]
    shuff=list(zip(info['ANSW_TEXT'],indices))
    shuff=[shuff[i] for i in shuffle]
    shuff_answ_text,indices=zip(*shuff)
    def picture(relier):
        pic=[macro('indent')+macro('resizebox',r'\linewidth')+'{!}{%'+newline()]
        pic+=[begin("tikzpicture")]
        for k,(subq,answ_text) in enumerate(zip(info['SUB_Q'],shuff_answ_text)) :
            pic+=[tikz_matching(k,subq,answ_text,gw=maxwidth_sub_q,dw=maxwidth_answ_text)]
        if relier:
            relie_indices = [indices.index(k) for k in range(len(indices))]
            pic+=[tikz_relie(relie_indices)]
        pic+=[end("tikzpicture")]
        pic+=['}']
        return pic
    if reveler :
        # sans les traits au 1er transparent, avec les traits ensuite
        out+=['\\only<1>{%']+picture(False)+['}%','\\only<2->{%']+picture(True)+['}%']
    else:
        out+=picture(corrige)
    if len(wooclap) : 
        out+=[end("blockWooclap")]
    else:
        out+=[end("blockQues")]
    out+=[end("frame")]
    outfile.write(newlines(out))
    pass
# --------------------------------------------------------------------------
def coderunner_to_latex(info,outfile,numlines=18,corrige=True):
    write_question_latex(info,outfile)
    outfile.write(begin("tikzpicture"))
    outfile.write(macro('draw')+"[gray!40] (0,0) grid[step=0.5cm](16.5cm,"+f"{numlines*0.5}cm)"+";\n")
    outfile.write(macro('draw')+"[ultra thick,inner sep=0] (0,0) rectangle (16.5cm,"+f"{numlines*0.5}cm)"+";\n")
    numline=numlines*0.5
    range_for=','.join([f"{numlines*0.5-k*0.5}" for k in range(1,3)])+',...,0.0} {\n'
    outfile.write(macro('foreach')+' '+macro('y')+'[count='+macro('n')+'] in {'+f"{range_for}")
    outfile.write(macro('node')+r"[anchor=east, font=\ttfamily\small,align=right] at (-0.1,"+macro('y')+') {'+macro('n')+"};\n")
    outfile.write("}\n")
    match info["CR_TYPE"]:
        case "python3" :
            language='[style=colorPython]\n'
        case "bash" :
            language='[style=colorBash]\n'
        case _ :
            # impossible : lib_qtex refuse tout autre #CR_TYPE
            raise ValueError(f"langage coderunner non supporté : {info['CR_TYPE']}")
    if corrige :
        code_displayed = info['CR_ANSWER']
    else:
        code_displayed = info['CR_PRELOAD']
    outfile.write(macro('node')+r"[anchor=north west, font=\ttfamily\small,inner sep=0] at (0.1,"+f"{numline}cm"+"+0.5ex) {"+\
                  begin("minipage",arguments=r"\linewidth")+"\n"+\
                  begin("lstlisting")+language+\
                  code_displayed+"\n"+\
                  end("lstlisting")+\
                  end("minipage")+"};\n")
    outfile.write(end("tikzpicture"))
# --------------------------------------------------------------------------
def qtex_to_latex(info,outfile,corrige,shuffle):
    match info["TYPE"]:
        case "multichoice":
            multichoice_to_latex(info,outfile,corrige=corrige,shuffle=shuffle)
        case "matching":
            matching_to_latex(info,outfile,corrige=corrige,shuffle=shuffle)
        case "coderunner":
            coderunner_to_latex(info,outfile,numlines=int(info['answerboxlines']),corrige=corrige)
        case "description":
            description_to_latex(info,outfile)
        case _:
            print("\n"f"le type {info['TYPE']} n'est pas disponible au format LaTeX""\n",file=sys.stderr)
    outfile.write(macro("clearpage")+"\n")
# --------------------------------------------------------------------------
def qtex_to_frame(info,outfile,corrige,shuffle,wooclap_name="",reveler=False):
    opts=dict(corrige=corrige,shuffle=shuffle,wooclap_name=wooclap_name,reveler=reveler)
    match info["TYPE"]:
        case "multichoice":
            multichoice_to_frame(info,outfile,**opts)
        case "matching":
            matching_to_frame(info,outfile,**opts)
        case _:
            print("\n"f"le type {info['TYPE']} n'est pas disponible au format frame (Beamer/LaTeX)""\n",file=sys.stderr)
    outfile.write("\n")
# --------------------------------------------------------------------------
def qtex_to_amc(info,outfile,corrige,shuffle):
    match info["TYPE"]:
        case "multichoice":
            multichoice_to_amc(info,outfile,corrige=corrige,shuffle=shuffle)
        case "matching":
            matching_to_amc(info,outfile,corrige=corrige,shuffle=shuffle)
        case "numerical":
            numerical_to_amc(info,outfile)
        case _:
            print("\n"f"le type {info['TYPE']} n'est pas disponible au format AMC""\n",file=sys.stderr)
    outfile.write("\n")
#--------------------------------------------------------------------------------------------------
def check_shuffle(value):
    # convertir en int et vérifier la valeur
    try:
        ivalue = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value} n'est pas un entier")
    if ivalue < 0:
        raise argparse.ArgumentTypeError(f"{value} doit être positif ou nul")
    return ivalue
#--------------------------------------------------------------------------------------------------
# nombre d'éléments mélangés : propositions (multichoice) ou paires (matching)
def nb_elements(info):
    match info["TYPE"]:
        case "matching":
            return min(len(info["SUB_Q"]), len(info["ANSW_TEXT"]))
        case _:
            return len(info.get("ANSW_TEXT") or [])
#--------------------------------------------------------------------------------------------------
# permutation des éléments d'une question :
#   - shuffle donné (-s) : la même permutation pour toutes les questions, elle doit
#     contenir exactement les indices 0..n-1 ;
#   - seed donnée (--seed) : permutation tirée avec la graine "<seed>:<ID>", donc
#     identique pour l'énoncé et le corrigé, et pour deux questions de même nom
#     (version française et anglaise) ;
#   - sinon : permutation aléatoire.
def permutation(info, shuffle=None, seed=None):
    n = nb_elements(info)
    if shuffle is not None:
        if sorted(shuffle) != list(range(n)):
            raise SystemExit(f"{info['ID']} : -s {' '.join(map(str, shuffle))} n'est pas "
                             f"une permutation de 0..{n-1} ({n} éléments à mélanger)")
        return list(shuffle)
    ordre = list(range(n))
    rng = random.Random(f"{seed}:{info['ID']}") if seed is not None else random
    rng.shuffle(ordre)
    return ordre
#--------------------------------------------------------------------------------------------------
# main parsing function
def parsing(frame=False):
    parser = argparse.ArgumentParser()
    parser.add_argument('-i','--input', nargs='+', type=argparse.FileType('r'),
                        help='input files (on single or a set)',required=True)
    parser.add_argument('-o','--output', nargs='?', type=argparse.FileType('a'),
                        default=sys.stdout, help='output file or stdout')
    parser.add_argument('-c','--corrige',   action='store_true', default=False, 
                         help='générer la version corrigée de la question')
    melange = parser.add_mutually_exclusive_group()
    melange.add_argument('-s','--shuffle',type=check_shuffle, nargs='+',metavar='I',
                         help='permutation des indices, appliquée à toutes les questions '
                              '(ex. 2 0 3 1 pour 4 propositions)')
    melange.add_argument('--seed',
                         help='graine du mélange : même ordre pour l\'énoncé et le corrigé '
                              '(et pour les versions FR/EN d\'une même question)')
    if frame :
        parser.add_argument('-w','--wooclap', default="", metavar='NOM',
                            help='bloc blockWooclap au lieu de blockQues ; NOM est affiché '
                                 'dans le titre du bloc (ex. "Cours03 -- code GPPQOR")')
        parser.add_argument('-r','--reveler', action='store_true', default=False,
                            help='énoncé au 1er transparent, correction révélée au 2e '
                                 '(\\color<2->, \\only<2->) comme dans les diapositives de cours')
        parser.add_argument('--couleurs', nargs=2, metavar=('BONNE','MAUVAISE'),
                            default=COULEURS_FRAME,
                            help='couleurs xcolor des bonnes et mauvaises réponses '
                                 '(défaut : OliveGreen BrickRed ; diapositives ESME : vertesme rougeesme)')
    args = parser.parse_args()
    if frame :
        parsing.frame_options = dict(wooclap_name=args.wooclap, reveler=args.reveler)
        COULEURS_FRAME[:] = args.couleurs
    output=args.output
    if output.name !="<stdout>":
        output.seek(0,0)
        output.truncate()
    dirname=os.path.dirname(args.input[0].name)
    path = './' if not dirname else dirname+'/'
    filespath=args.input
    return path,filespath,output,args.corrige,(args.shuffle,args.seed)
#--------------------------------------------------------------------------------------------------
LATEX_ESC = {
    "\\": r"\textbackslash{}",
    "{":  r"\{",
    "}":  r"\}",
    "#":  r"\#",
    "_":  r"\_",
    "$":  r"\$",
    "%":  r"\%",
    "^":  r"\textasciicircum{}",
    "~":  r"\textasciitilde{}",
}
LATEX_ESC_RE = re.compile("[" + re.escape("".join(LATEX_ESC)) + "]")
# annule LATEX_ESC (chemins de fichiers déjà échappés, ex. src d'une balise <img>)
def latex_unescape(t):
    for c, esc in LATEX_ESC.items():
        if c != "\\": t = t.replace(esc, c)
    return t.replace(LATEX_ESC["\\"], "\\")
def html_to_tex(info):
    filters=[]
    filters+=[lambda t : LATEX_ESC_RE.sub(lambda m: LATEX_ESC[m.group()], t)]
    # <br> (ex. contenu d'un fichier ligne par ligne dans un <tt>) : saut de ligne LaTeX
    filters+=[lambda t : re.sub(r"<br\s*/?>[ \t]*\n?", r"\\newline{}\n", t, flags=re.IGNORECASE)]
    filters+= [lambda t: re.sub(r"<tt>(.*?)</tt>",lambda m: r"\texttt{" + m.group(1).replace("'", r"\textquotesingle{}") + "}",t,flags=re.DOTALL)]
    filters+=[lambda t : re.sub(r"<strong>(.*?)</strong>", r"\\textbf{\1}", t)]
    filters+=[lambda t : re.sub(r"<p>(.*?)</p>", r"\1", t, flags=re.DOTALL)]
    filters+=[lambda t : re.sub(r"<pre>(.*?)</pre>", r"\\begin{verbatim}\n\1\\end{verbatim}", t, flags=re.DOTALL)]
    filters+=[lambda t : re.sub(r"<ul>(.*?)</ul>", r"\\begin{itemize}\1\\end{itemize}", t, flags=re.DOTALL)]
    filters+=[lambda t : re.sub(r"<li>(.*?)</li>", r"\\item \1", t, flags=re.DOTALL)]
    filters+=[lambda t : re.sub(r"&dollar;", r"\\$", t)]
    filters+=[lambda t : re.sub(r"&amp;", r"\\&", t)]
    filters+=[lambda t : re.sub(r"&gt;", r">", t)]
    filters+=[lambda t : re.sub(r"&lt;", r"<", t)]
    filters+=[lambda t : re.sub(r"<img[^>]*\bsrc=\"([^\"]+)\"[^>]*>",
                                lambda m: "\\begin{center}\n\\includegraphics[width=0.5\\linewidth]{"+latex_unescape(m.group(1))+"}\\end{center}\n",
                                t,flags=re.DOTALL)]
    filters+=[lambda t : re.sub(r"@@PLUGINFILE@@",rf"{info['PATH']}assets",t,flags=re.DOTALL)]
    for key in info :
        # code, identifiants et chemins de fichiers : pas d'échappement LaTeX
        if key in ["CR_PRELOAD","CR_ANSWER","ID","NAME","PATH","Q_IMG","ANSW_IMG"] : continue
        for f in filters:
            if info[key] is not None :
                if isinstance(info[key],list):
                    if all(e is not None for e in info[key]) :
                        info[key]=list(map(f,info[key]))
                else:
                    info[key]=f(info[key])
#--------------------------------------------------------------------------------------------------
def printinfodebug(file,info):
    print(f"\n{64*'-'}",file=sys.stderr)
    print(f"{file.name}",file=sys.stderr)
    print(f"\ttype : {info['TYPE']}\n\tname : {info['NAME']}\n\ttags : {info['TAGS']} ",file=sys.stderr)
    print(f"{64*'-'}",file=sys.stderr)

#--------------------------------------------------------------------------------------------------
def read_or_exit(path, file):
    try:
        return readqtex(path, file)
    except ParseError as err:
        print(err, file=sys.stderr)      # str(err) = "fichier:ligne [code] : message"
        sys.exit(1)
#--------------------------------------------------------------------------------------------------
def main_qtex_to_latex():
    path,filespath,outfile,corrige,shuffle=parsing()
    for file in filespath :
        if file.name.endswith("category.qtex"): continue
        info=read_or_exit(path, file)          # ← remplace readqtex(path,file)
        html_to_tex(info)
        qtex_to_latex(info,outfile,corrige,permutation(info,*shuffle))
        printinfodebug(file,info)
#--------------------------------------------------------------------------------------------------
def main_qtex_to_frame():
    path,filespath,outfile,corrige,shuffle=parsing(frame=True)
    for file in filespath :
        if file.name.endswith("category.qtex"): continue
        info=read_or_exit(path, file)          # ← remplace readqtex(path,file)
        html_to_tex(info)
        qtex_to_frame(info,outfile,corrige,permutation(info,*shuffle),**parsing.frame_options)
        printinfodebug(file,info)
#--------------------------------------------------------------------------------------------------
def main_qtex_to_amc():
    path,filespath,outfile,corrige,shuffle=parsing()
    for file in filespath :
        if file.name.endswith("category.qtex"): continue
        info=read_or_exit(path, file)          # ← remplace readqtex(path,file)
        html_to_tex(info)
        qtex_to_amc(info,outfile,corrige,permutation(info,*shuffle))
        printinfodebug(file,info)


