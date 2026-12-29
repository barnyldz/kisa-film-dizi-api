"""Kısa film ve dizi izleme önerisi API'si."""
from datetime import date

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import db

TURLER = ("film", "dizi")
HTTP_MESAJLARI = {404: "Kaynak bulunamadı", 405: "Bu yöntem desteklenmiyor"}


def hata(mesaj, kod):
    return jsonify({"hata": mesaj}), kod


def dogrula(veri):
    """(temiz_veri, None) veya (None, hata_mesaji) döndürür."""
    if not isinstance(veri, dict):
        return None, "Gövde geçerli bir JSON nesnesi olmalı"
    temiz = {}
    for alan in ("baslik", "tur", "kategori"):
        deger = veri.get(alan)
        if not isinstance(deger, str) or not deger.strip():
            return None, f"'{alan}' zorunludur ve metin olmalı"
        temiz[alan] = deger.strip()
    if len(temiz["baslik"]) > 200:
        return None, "'baslik' en fazla 200 karakter olabilir"
    if temiz["tur"] not in TURLER:
        return None, "'tur' yalnızca 'film' veya 'dizi' olabilir"
    sinirlar = {
        "sure_dk": (1, 60),
        "yayin_yili": (1888, date.today().year),
        "puan": (1, 10),
    }
    for alan, (en_az, en_cok) in sinirlar.items():
        deger = veri.get(alan)
        if deger is not None and (type(deger) is not int or not en_az <= deger <= en_cok):
            return None, f"'{alan}' {en_az} ile {en_cok} arasında tam sayı olmalı"
        temiz[alan] = deger
    return temiz, None


def bul(kayit_id):
    sorgu = "SELECT * FROM oneri WHERE id = ?"
    return db.get_db().execute(sorgu, (kayit_id,)).fetchone()


def create_app(db_yolu="oneriler.db"):
    app = Flask(__name__)
    app.config["DB_YOLU"] = db_yolu
    app.json.ensure_ascii = False
    db.init_app(app)

    @app.get("/")
    def ana_ekran():
        return jsonify({
            "ad": "Kısa Film ve Dizi Öneri API",
            "aciklama": "Kısa sürede izleyecek bir şey arayanlara öneri sunar.",
            "endpointler": [
                "GET /",
                "GET /api/oneriler?q=",
                "GET /api/oneriler/rastgele?tur=&kategori=&max_sure=",
                "GET /api/oneriler/<id>",
                "POST /api/oneriler",
                "PUT /api/oneriler/<id>",
                "DELETE /api/oneriler/<id>",
            ],
        })

    @app.get("/api/oneriler")
    def listele():
        q = request.args.get("q", "").strip()
        sorgu = "SELECT * FROM oneri WHERE instr(kucult(baslik), kucult(?)) > 0 ORDER BY id"
        return jsonify([dict(s) for s in db.get_db().execute(sorgu, (q,))])

    @app.get("/api/oneriler/rastgele")
    def rastgele():
        tur = request.args.get("tur", "")
        kategori = request.args.get("kategori", "")
        max_sure = request.args.get("max_sure", type=int)
        if "max_sure" in request.args and max_sure is None:
            return hata("'max_sure' tam sayı olmalı", 400)
        sorgu = """SELECT * FROM oneri
                   WHERE (:tur = '' OR tur = :tur)
                     AND (:kategori = '' OR kucult(kategori) = kucult(:kategori))
                     AND (:max_sure IS NULL OR sure_dk <= :max_sure)
                   ORDER BY RANDOM() LIMIT 1"""
        degerler = {"tur": tur, "kategori": kategori, "max_sure": max_sure}
        satir = db.get_db().execute(sorgu, degerler).fetchone()
        if satir is None:
            return hata("Bu ölçütlere uyan öneri yok", 404)
        return jsonify(dict(satir))

    @app.get("/api/oneriler/<int:kayit_id>")
    def getir(kayit_id):
        satir = bul(kayit_id)
        if satir is None:
            return hata("Kayıt bulunamadı", 404)
        return jsonify(dict(satir))

    @app.post("/api/oneriler")
    def ekle():
        veri, mesaj = dogrula(request.get_json(silent=True))
        if mesaj:
            return hata(mesaj, 400)
        baglanti = db.get_db()
        imlec = baglanti.execute(
            "INSERT INTO oneri (baslik, tur, kategori, sure_dk, yayin_yili, puan) "
            "VALUES (:baslik, :tur, :kategori, :sure_dk, :yayin_yili, :puan)",
            veri,
        )
        baglanti.commit()
        return jsonify(dict(bul(imlec.lastrowid))), 201

    @app.put("/api/oneriler/<int:kayit_id>")
    def guncelle(kayit_id):
        if bul(kayit_id) is None:
            return hata("Kayıt bulunamadı", 404)
        veri, mesaj = dogrula(request.get_json(silent=True))
        if mesaj:
            return hata(mesaj, 400)
        baglanti = db.get_db()
        baglanti.execute(
            "UPDATE oneri SET baslik = :baslik, tur = :tur, kategori = :kategori, "
            "sure_dk = :sure_dk, yayin_yili = :yayin_yili, puan = :puan WHERE id = :id",
            {**veri, "id": kayit_id},
        )
        baglanti.commit()
        return jsonify(dict(bul(kayit_id)))

    @app.delete("/api/oneriler/<int:kayit_id>")
    def sil(kayit_id):
        baglanti = db.get_db()
        imlec = baglanti.execute("DELETE FROM oneri WHERE id = ?", (kayit_id,))
        baglanti.commit()
        if imlec.rowcount == 0:
            return hata("Kayıt bulunamadı", 404)
        return "", 204

    @app.errorhandler(HTTPException)
    def http_hatasi(e):
        return hata(HTTP_MESAJLARI.get(e.code, e.description), e.code)

    @app.errorhandler(Exception)
    def beklenmeyen_hata(e):
        app.logger.exception(e)
        return hata("Beklenmeyen bir sunucu hatası oluştu", 500)

    return app


if __name__ == "__main__":
    create_app().run()
    