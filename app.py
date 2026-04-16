from flask import Flask, request, jsonify, send_file
import json
import os
from datetime import datetime
import io

app = Flask(__name__)

def generate_x81(rapport):
    datum_heute = datetime.now().strftime("%Y-%m-%d")
    zeit_heute = datetime.now().strftime("%H:%M:%S")
    rapport_id = f"RPT-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    baustelle = rapport.get('baustelle', 'Unbekannt')
    datum = rapport.get('datum', datum_heute)
    taetig = rapport.get('taetigkeitstext', '')
    personal = rapport.get('personal', [])
    material = rapport.get('material', [])
    
    def item(id_nr, rnr, menge, qu, kurztext, langtext, timequ=None):
        tq = f"<TimeQu>{timequ}</TimeQu>" if timequ else ""
        # XML-Sonderzeichen escapen
        kurztext = kurztext.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        langtext = langtext.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        return f'<Item ID="ID{id_nr}" RNoPart="{rnr}"><Qty>{menge}</Qty><QU>{qu}</QU>{tq}<Description><CompleteText><DetailTxt><Text><span>{langtext}</span></Text></DetailTxt><OutlineText><OutlTxt><TextOutlTxt><span>{kurztext}</span></TextOutlTxt></OutlTxt></OutlineText></CompleteText></Description></Item>'

    items = ""
    rnr = 1
    id_base = 200001

    for p in personal:
        name = p.get('name', '')
        stunden = p.get('stunden', 0)
        items += item(id_base, rnr, int(stunden), "Std",
                     "Regiestunde Monteur",
                     f"Regiestunde Monteur – {name}",
                     timequ=stunden)
        rnr += 1
        id_base += 1

    for m in material:
        bezeichnung = m.get('bezeichnung', '')
        menge = m.get('menge', 1)
        einheit = m.get('einheit', 'Stk')
        items += item(id_base, rnr, menge, einheit,
                     bezeichnung[:80],
                     bezeichnung[:80])
        rnr += 1
        id_base += 1

    taetig_escaped = taetig.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    baustelle_escaped = baustelle.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<GAEB xmlns="http://www.gaeb.de/GAEB_DA_XML/200407"><GAEBInfo><Version>3.1</Version><VersDate>2004-07</VersDate><Date>{datum_heute}</Date><Time>{zeit_heute}</Time><ProgSystem>Zettel-Meister</ProgSystem><ProgName>Zettel-Meister</ProgName></GAEBInfo><PrjInfo><NamePrj>{baustelle_escaped}</NamePrj><LblPrj>{rapport_id}</LblPrj><Descrip><span>Rapport vom {datum}</span></Descrip><Cur>EUR</Cur><CurLbl>EUR</CurLbl></PrjInfo><Award><DP>81</DP><AwardInfo><Cur>EUR</Cur><CurLbl>EUR</CurLbl></AwardInfo><OWN><Address><Name1>Zettel-Meister</Name1></Address></OWN><AddText><DetailAddText><span>{taetig_escaped}</span></DetailAddText></AddText><BoQ ID="ID0"><BoQInfo><n>Aufbau</n><LblBoQ>{baustelle_escaped}</LblBoQ><Date>{datum_heute}</Date><OutlCompl>AllTxt</OutlCompl><BoQBkdn><Type>BoQLevel</Type><LblBoQBkdn>Titel Ebene 1</LblBoQBkdn><Length>1</Length><Num>No</Num></BoQBkdn><BoQBkdn><Type>Item</Type><LblBoQBkdn>Position</LblBoQBkdn><Length>1</Length><Num>No</Num></BoQBkdn><BoQBkdn><Type>Index</Type><LblBoQBkdn>Index</LblBoQBkdn><Length>1</Length><Num>No</Num></BoQBkdn><LblTime>Std</LblTime><Totals><Total>0</Total><VAT>19.00</VAT><TotalGross>0</TotalGross></Totals></BoQInfo><BoQBody><BoQCtgy ID="ID200000" RNoPart="1"><LblTx><span>Regiearbeiten – {baustelle_escaped}</span></LblTx><BoQBody><Itemlist>{items}</Itemlist></BoQBody></BoQCtgy></BoQBody></BoQ></Award></GAEB>'''

    return xml, rapport_id

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})

@app.route('/generate-x81', methods=['POST'])
def generate():
    try:
        rapport = request.get_json()
        if not rapport:
            return jsonify({"error": "Kein JSON empfangen"}), 400
        
        xml_content, rapport_id = generate_x81(rapport)
        
        # Als Datei zurückschicken
        buffer = io.BytesIO(xml_content.encode('utf-8'))
        buffer.seek(0)
        
        filename = f"{rapport_id}.x81"
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=filename,
            mimetype='application/xml'
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
