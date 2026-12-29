-- ApexFit — 8. Hafta (Vize Dönemi) Çoklu Mağaza Fiyat Karşılaştırma ve Fiyat Geçmişi İlişkisel Şeması
-- İlişkisel Yapı: KATEGORI (1) -> (N) URUN; URUN (1) -> (N) FIYAT_TEKLIFI;
--                 MAGAZA (1) -> (N) FIYAT_TEKLIFI; FIYAT_TEKLIFI (1) -> (N) FIYAT_GECMISI

CREATE TABLE Kategori (
    kategori_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad TEXT NOT NULL UNIQUE,
    aciklama TEXT
);

CREATE TABLE Magaza (
    magaza_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad TEXT NOT NULL UNIQUE,
    web_adresi TEXT
);

CREATE TABLE Urun (
    urun_id INTEGER PRIMARY KEY AUTOINCREMENT,
    kategori_id INTEGER NOT NULL,
    ad TEXT NOT NULL,
    marka TEXT,
    model TEXT,
    CONSTRAINT FK_Urun_Kategori FOREIGN KEY (kategori_id) REFERENCES Kategori(kategori_id)
);

CREATE TABLE Fiyat_Teklifi (
    teklif_id INTEGER PRIMARY KEY AUTOINCREMENT,
    urun_id INTEGER NOT NULL,
    magaza_id INTEGER NOT NULL,
    fiyat REAL NOT NULL CHECK (fiyat >= 0),
    para_birimi TEXT NOT NULL DEFAULT 'TRY',
    kayit_tarihi TEXT NOT NULL,
    CONSTRAINT FK_Teklif_Urun FOREIGN KEY (urun_id) REFERENCES Urun(urun_id),
    CONSTRAINT FK_Teklif_Magaza FOREIGN KEY (magaza_id) REFERENCES Magaza(magaza_id)
);

CREATE TABLE Fiyat_Gecmisi (
    gecmis_id INTEGER PRIMARY KEY AUTOINCREMENT,
    teklif_id INTEGER NOT NULL,
    fiyat REAL NOT NULL CHECK (fiyat >= 0),
    tarih TEXT NOT NULL,
    CONSTRAINT FK_Gecmis_Teklif FOREIGN KEY (teklif_id) REFERENCES Fiyat_Teklifi(teklif_id)
);
