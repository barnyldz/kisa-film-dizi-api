CREATE TABLE IF NOT EXISTS oneri (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    baslik TEXT NOT NULL CHECK (length(baslik) <= 200),
    tur TEXT NOT NULL CHECK (tur IN ('film', 'dizi')),
    kategori TEXT NOT NULL,
    sure_dk INTEGER,
    yayin_yili INTEGER,
    puan INTEGER,
    olusturma TEXT DEFAULT CURRENT_TIMESTAMP
);
