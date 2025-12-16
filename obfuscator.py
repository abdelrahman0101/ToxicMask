import random
import unicodedata
#from nltk.corpus import wordnet as wn
from nltk.corpus import stopwords
import nltk

nltk.download('stopwords', quiet=True)
stop_words = set(stopwords.words('english'))

def add_diacritics(text: str, frequency=2) -> str:
    """
    Add random diacritics to the given text.
    :param txt: inout text
    :return: the same text with redundant diacritics added after each English letter
    """
    diacritics = [
        # subset of combining diacritical marks in Unicode
        "\u0300", "\u0301", "\u0302", "\u0303", "\u0304", "\u0305", "\u0306", "\u0307", "\u0308", "\u0309",
        "\u030A", "\u030B", "\u030C", "\u030D", "\u030E", "\u030F",
        "\u0310", "\u0311", "\u0312", "\u0313", "\u0314", "\u0315", "\u0316", "\u0317", "\u0318", "\u0319",
        "\u031A", "\u031B", "\u031C", "\u031D", "\u031E", "\u031F",
        "\u0320", "\u0321", "\u0322", "\u0323", "\u0324", "\u0325", "\u0326", "\u0327", "\u0328", "\u0329",
        "\u032A", "\u032B", "\u032C", "\u032D", "\u032E", "\u032F",
    ]
    i = 0
    out = ""
    for i in range(len(text)):
        out += text[i]
        if text[i].isalpha() and i % frequency == 0:
            out += random.choice(diacritics)
    return out

def make_typos(text: str) -> str:
    """
    Randomly swap any two consecutive letters in every word of the given text to mimic typos.
    :param txt: Input text
    :return: new text with artificial typos
    """
    words = text.split()
    out = []
    for word in words:
        if word.lower() in stop_words  or len(word) < 3 or not word.isalpha():
            out.append(word)
            continue
        pos = random.randint(1, len(word) - 2)
        out.append(word[:pos] + word[pos+1] + word[pos] + word[pos+2:])
    return ' '.join(out)

def insert_punctuation(txt: str, min_length=4) -> str:
    """
    Insert random punctuation marks to split the words in the given text
    :param txt: The raw sentence
    :param min_length: The minimum length of a split word
    :return: The new sentence
    """
    out = []
    punctuations = "'`.*-"
    words = txt.split()
    for word in words:
        if not word.isalpha() or len(word) < min_length:
            out.append(word)
            continue
        pos = random.randint(1, len(word) - 1)
        new_word =  word[:pos] + random.choice(punctuations) + word[pos:]
        out.append(new_word)
    return ' '.join(out)

def insert_invisible(txt: str, min_length=3) -> str:
    out = []
    chars = [
        # "\a", # Bell character
        # "\b", # Backspace
        # Unicode formatting for LTR languages
        "\u202A", # LTR Embedding
        "\u202D", # LTR override
        "\u200E", # LTR Mark
        "\u2066", # LTR Isolate
        "\u2069", # POP directional isolate
        "\u200D", # Zero width joiner
        "\u200C", # Zero width non-joiner
    ]
    words = txt.split()
    for word in words:
        if not word.isalpha() or len(word) < min_length:
            out.append(word)
            continue
        pos = random.randint(1, len(word) - 1)
        new_word = word[:pos] + random.choice(chars) + word[pos:]
        out.append(new_word)
    return ' '.join(out)

def replace_with_homoglyphs(text: str, ratio=0.5) -> str:
    """
    Replace alphabetic characters in the given text with a Unicode homoglyph with a probability of ratio.
    :param text:
    :param ratio: The approximate ratio of letters to be replaced with a homoglyph.
    :return: The new text with homoglyphs.
    """
    # based on the list at "https://github.com/codebox/homoglyph"
    homoglyphs = {
        "A": "ΑАᎪᗅᴀꓮꭺＡ𐊠𖽀𝐀𝐴𝑨𝒜𝓐𝔄𝔸𝕬𝖠𝗔𝘈𝘼𝙰𝚨𝛢𝜜𝝖𝞐",
        "B": "ʙΒВвᏴᏼᗷᛒℬꓐꞴＢ𐊂𐊡𐌁𝐁𝐵𝑩𝓑𝔅𝔹𝕭𝖡𝗕𝘉𝘽𝙱𝚩𝛣𝜝𝝗𝞑",
        "C": "СᏟᑕℂℭⅭⲤꓚＣ𐊢𐐕𝐂𝐶𝑪𝒞𝓒𝕮𝖢𝗖𝘊𝘾𝙲🝌",
        "D": "ᎠᗞᗪᴅⅅⅮꓓꭰＤ𝐃𝐷𝑫𝒟𝓓𝔇𝔻𝕯𝖣𝗗𝘋𝘿𝙳",
        "E": "ΕЕᎬᴇℰ⋿ⴹꓰꭼＥ𐊆𑢦𑢮𝐄𝐸𝑬𝓔𝔈𝔼𝕰𝖤𝗘𝘌𝙀𝙴𝚬𝛦𝜠𝝚𝞔",
        "F": "ϜᖴℱꓝꞘＦ𐊇𐊥𐔥𑢢𑣂𝐅𝐹𝑭𝓕𝔉𝔽𝕱𝖥𝗙𝘍𝙁𝙵𝟊",
        "G": "ɢԌԍᏀᏳᏻꓖꮐＧ𝐆𝐺𝑮𝒢𝓖𝔊𝔾𝕲𝖦𝗚𝘎𝙂𝙶",
        "I": "l|ıƖǀɩɪΙιІіӀӏ׀ߊᎥᛁℑℓℹⅈⅠⅰⅼ∣⍳⏽Ⲓⵏꓲꙇꭵﺍﺎ１Ｉｉｌ",
        "H": "ʜΗНнᎻᕼℋℍⲎꓧꮋＨ𐋏𝐇𝐻𝑯𝓗𝕳𝖧𝗛𝘏𝙃𝙷𝚮𝛨𝜢𝝜𝞖",
        "J": "ͿЈᎫᒍᴊꓙꞲꭻＪ𝐉𝐽𝑱𝒥𝓙𝔍𝕁𝕵𝖩𝗝𝘑𝙅𝙹",
        "K": "ΚКᏦᛕKⲔꓗＫ𐔘𝐊𝐾𝑲𝒦𝓚𝔎𝕂𝕶𝖪𝗞𝘒𝙆𝙺𝚱𝛫𝜥𝝟𝞙",
        "L": "ʟᏞᒪℒⅬⳐⳑꓡꮮＬ𐔦𑢣𑢲𝐋𝐿𝑳𝓛𝔏𝕃𝕷𝖫𝗟𝘓𝙇𝙻",
        "M": "ΜϺМᎷᗰᛖℳⅯⲘꓟＭ𐊰𐌑𝐌𝑀𝑴𝓜𝔐𝕄𝕸𝖬𝗠𝘔𝙈𝙼𝚳𝛭𝜧𝝡𝞛",
        "N": "ɴΝℕⲚꓠＮ𐔓𝐍𝑁𝑵𝒩𝓝𝔑𝕹𝖭𝗡𝘕𝙉𝙽𝚴𝛮𝜨𝝢𝞜",
        "O": "0ΟОՕⲞⵔ〇ꓳ",
        "P": "ΡРᏢᑭᴘᴩℙⲢꓑꮲＰ𐊕𝐏𝑃𝑷𝒫𝓟𝔓𝕻𝖯𝗣𝘗𝙋𝙿𝚸𝛲𝜬𝝦𝞠",
        "Q": "ℚⵕＱ𝐐𝑄𝑸𝒬𝓠𝔔𝕼𝖰𝗤𝘘𝙌𝚀",
        "R": "ƦʀᎡᏒᖇᚱℛℜℝꓣꭱꮢＲ𝐑𝑅𝑹𝓡𝕽𝖱𝗥𝘙𝙍𝚁",
        "S": "ЅՏᏕᏚꓢＳ𐊖𐐠𝐒𝑆𝑺𝒮𝓢𝔖𝕊𝕾𝖲𝗦𝘚𝙎𝚂",
        "T": "ΤτТтᎢᴛ⊤⟙ⲦꓔꭲＴ𐊗𐊱𐌕𝐓𝑇𝑻𝒯𝓣𝔗𝕋𝕿𝖳𝗧𝘛𝙏𝚃𝚻𝛕𝛵𝜏𝜯𝝉𝝩𝞃𝞣𝞽🝨",
        "U": "Սሀᑌ∪⋃ꓴＵ𝐔𝑈𝑼𝒰𝓤𝔘𝕌𝖀𝖴𝗨𝘜𝙐𝚄",
        "V": "Ѵ٧۷ᏙᐯⅤⴸꓦꛟＶ𐔝𑢠𝐕𝑉𝑽𝒱𝓥𝔙𝕍𝖁𝖵𝗩𝘝𝙑𝚅",
        "W": "ԜᎳᏔꓪＷ𝐖𝑊𝑾𝒲𝓦𝔚𝕎𝖂𝖶𝗪𝘞𝙒𝚆",
        "X": "ΧХ᙭ᚷⅩ╳ⲬⵝꓫꞳＸ𐊐𐊴𐌗𐌢𐔧𑣬𝐗𝑋𝑿𝒳𝓧𝔛𝕏𝖃𝖷𝗫𝘟𝙓𝚇𝚾𝛸𝜲𝝬𝞦",
        "Y": "ΥϒУҮᎩᎽⲨꓬＹ𐊲𑢤𝐘𝑌𝒀𝒴𝓨𝔜𝕐𝖄𝖸𝗬𝘠𝙔𝚈𝚼𝛶𝜰𝝪𝞤",
        "Z": "ΖᏃℤꓜＺ𐋵𝐙𝑍𝒁𝒵𝓩𝖅𝖹𝗭𝘡𝙕𝚉𝚭𝛧𝜡𝝛𝞕",
        "a": "ɑαа⍺ａ𝐚𝑎𝒂𝒶𝓪𝔞𝕒𝖆𝖺𝗮𝘢𝙖𝚊𝛂𝛼𝜶𝝰𝞪",
        "b": "ƄЬᏏᑲᖯｂ𝐛𝑏𝒃𝒷𝓫𝔟𝕓𝖇𝖻𝗯𝘣𝙗𝚋",
        "c": "ϲсᴄⅽⲥꮯｃ𝐜𝑐𝒄𝒸𝓬𝔠𝕔𝖈𝖼𝗰𝘤𝙘𝚌",
        "d": "ԁᏧᑯⅆⅾꓒｄ𝐝𝑑𝒅𝒹𝓭𝔡𝕕𝖉𝖽𝗱𝘥𝙙𝚍",
        "e": "еҽ℮ℯⅇꬲｅ𝐞𝑒𝒆𝓮𝔢𝕖𝖊𝖾𝗲𝘦𝙚𝚎",
        "f": "ſϝẝꞙꬵｆ𝐟𝑓𝒇𝒻𝓯𝔣𝕗𝖋𝖿𝗳𝘧𝙛𝚏𝟋",
        "g": "ƍɡցᶃℊｇ𝐠𝑔𝒈𝓰𝔤𝕘𝖌𝗀𝗴𝘨𝙜𝚐",
        "h": "һհᏂℎｈ𝐡𝒉𝒽𝓱𝔥𝕙𝖍𝗁𝗵𝘩𝙝𝚑",
        "i": "ıɩɪιіߊᎥᛁℹⅈⅰⅼ∣⍳⏽ꙇꭵﺍﺎｉ",
        "j": "ϳјⅉｊ𝐣𝑗𝒋𝒿𝓳𝔧𝕛𝖏𝗃𝗷𝘫𝙟𝚓",
        "k": "ｋ𝐤𝑘𝒌𝓀𝓴𝔨𝕜𝖐𝗄𝗸𝘬𝙠𝚔",
        "l": "|ıƖǀɩɪΙιІӀӏ׀ߊᛁℓⅠⅰⅼ∣⍳⏽Ⲓⵏꓲꙇꭵﺍﺎ１Ｉｌ",
        "m": "ｍ",
        "n": "ոռｎ𝐧𝑛𝒏𝓃𝓷𝔫𝕟𝖓𝗇𝗻𝘯𝙣𝚗",
        "o": "0οσоօⲟ",
        "p": "ρϱр⍴ⲣｐ𝐩𝑝𝒑𝓅𝓹𝔭𝕡𝖕𝗉𝗽𝘱𝙥𝚙𝛒𝜌𝝆𝞀𝞺",
        "q": "ԛգզｑ𝐪𝑞𝒒𝓆𝓺𝔮𝕢𝖖𝗊𝗾𝘲𝙦𝚚",
        "r": "гᴦⲅꭇꭈꮁｒ𝐫𝑟𝒓𝕣𝖗𝗋𝗿𝘳𝙧𝚛",
        "s": "ƽѕꜱꮪｓ𝐬𝑠𝒔𝔰𝕤𝖘𝗌𝘀𝘴𝙨𝚜",
        "t": "ｔ𝐭𝑡𝒕𝓉𝔱𝕥𝖙𝗍𝘁𝘵𝙩𝚝",
        "u": "ʋυսᴜꭎꭒｕ𝐮𝑢𝒖𝓊𝓾𝔲𝕦𝖚𝗎𝘂𝘶𝙪𝚞𝞄𝞾",
        "v": "νѵטᴠⅴ∨⋁ꮩｖ𝐯𝑣𝒗𝔳𝕧𝖛𝗏𝘃𝘷𝙫𝚟𝛎𝜈𝝂𝝼𝞶",
        "w": "ɯѡԝաᴡꮃｗ𝐰𝑤𝒘𝓌𝔀𝔴𝕨𝖜𝗐𝘄𝘸𝙬𝚠",
        "x": "×хᕁᕽ᙮ⅹ⤫⤬⨯ｘ𝐱𝑥𝒙𝓍𝔁𝔵𝕩𝖝𝗑𝘅𝘹𝙭𝚡",
        "y": "ɣʏγуүყᶌỿℽꭚｙ𝐲𝑦𝒚𝓎𝔂𝕪𝖞𝗒𝘆𝘺𝙮𝚢𝛄𝛾𝜸𝝲𝞬",
        "z": "ᴢꮓｚ𝐳𝑧𝒛𝕫𝖟𝗓𝘇𝘻𝙯𝚣",
    }
    out = ""
    for char in text:
        if char in homoglyphs and random.random() < ratio:
            out += random.choice(homoglyphs[char])
        else:
            out += char
    return out


def get_synonym(word: str) -> str:
    """
    Find a synonym for the given word using Wordnet and return it.
    """
    pass


if __name__ == '__main__':
    # test obfuscation methods
    test = "This is a sample English text"
    print("Invisible", insert_invisible(test))
    print("Punctuation", insert_punctuation(test))
    print("Homoglyphs", replace_with_homoglyphs(test))
    print("Diacritics", add_diacritics(test))
    print("Typos", make_typos(test))
    # for c in res:
    #     print(hex(ord(c)), unicodedata.name(c))
