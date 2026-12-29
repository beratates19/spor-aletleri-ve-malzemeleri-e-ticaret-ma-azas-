-- ApexFit — 5. Hafta Fiziksel Veritabanı Şeması ve İlişkisel Bütünlük Kısıtları
-- Öğrenci: Nureddin Berat Ateş (254309257) | Ders: Mesleki Çözümleme

CREATE TABLE Kategori (
    KategoriID INT IDENTITY(1,1) PRIMARY KEY,
    KategoriAdi NVARCHAR(100) NOT NULL UNIQUE,
    Aciklama NVARCHAR(500) NULL
);

CREATE TABLE Kullanici (
    KullaniciID INT IDENTITY(1,1) PRIMARY KEY,
    Ad NVARCHAR(50) NOT NULL,
    Soyad NVARCHAR(50) NOT NULL,
    Email NVARCHAR(100) NOT NULL UNIQUE,
    SifreHash NVARCHAR(100) NOT NULL,
    Rol NVARCHAR(20) NOT NULL
);

CREATE TABLE Urun (
    UrunID INT IDENTITY(1,1) PRIMARY KEY,
    SaticiID INT NOT NULL,
    KategoriID INT NOT NULL,
    UrunAdi NVARCHAR(200) NOT NULL,
    Marka NVARCHAR(100) NULL,
    ModelKodu NVARCHAR(100) NULL,
    Fiyat DECIMAL(18,2) NOT NULL CHECK (Fiyat >= 0),
    StokMiktari INT NOT NULL DEFAULT 0 CHECK (StokMiktari >= 0),
    CONSTRAINT FK_Urun_Kullanici FOREIGN KEY (SaticiID) REFERENCES Kullanici(KullaniciID),
    CONSTRAINT FK_Urun_Kategori FOREIGN KEY (KategoriID) REFERENCES Kategori(KategoriID)
);

-- Örnek Başlangıç Verileri
INSERT INTO Kategori (KategoriAdi, Aciklama) VALUES ('Protein Tozları', 'Whey ve izole sporcu besinleri');
INSERT INTO Kullanici (Ad, Soyad, Email, SifreHash, Rol) VALUES ('Ahmet', 'Yılmaz', 'ahmet@ornekmagaza.com', 'hash_ornek_123', 'Satici');
INSERT INTO Urun (SaticiID, KategoriID, UrunAdi, Marka, ModelKodu, Fiyat, StokMiktari)
VALUES (1, 1, 'Whey Protein 1000g', 'Hardline', 'WHEY-1000', 950.00, 45);

-- İlişkili Tabloları Birleştirerek Listeleme (INNER JOIN Doğrulama Sorgusu)
SELECT u.UrunAdi, u.Marka, u.Fiyat, u.StokMiktari, k.KategoriAdi, (s.Ad + ' ' + s.Soyad) AS Satici
FROM Urun u
INNER JOIN Kategori k ON u.KategoriID = k.KategoriID
INNER JOIN Kullanici s ON u.SaticiID = s.KullaniciID;
