# word_to_pdf.py
# Gereksinim: py -m pip install pywin32
# Sistemde Microsoft Word kurulu olmalıdır.
# PROJENİN YAPISIYLA ALAKASI YOK , FARKLI BİR İŞ İÇİN KULLANDIM !!!!!!


import os
import sys
import win32com.client

def word_to_pdf(word_path: str, pdf_path: str = None) -> str:
    """
    Word dosyasını Microsoft Word COM otomasyonu ile PDF'e çevirir.
    """
    if not os.path.exists(word_path):
        raise FileNotFoundError(f"Word dosyası bulunamadı: {word_path}")

    if pdf_path is None:
        pdf_path = os.path.splitext(word_path)[0] + ".pdf"

    # Mutlak yollar (Word COM mutlak yol ister)
    word_path = os.path.abspath(word_path)
    pdf_path = os.path.abspath(pdf_path)

    print(f"Çevriliyor: {word_path} -> {pdf_path}")

    word = None
    doc = None
    try:
        # Word uygulamasını başlat (arka planda)
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False

        # Word dosyasını aç
        doc = word.Documents.Open(word_path)

        # PDF olarak kaydet (FileFormat=17 -> wdFormatPDF)
        doc.SaveAs(pdf_path, FileFormat=17)
        print("İşlem tamamlandı.")

    finally:
        # Temizlik: önce dokümanı kapat, sonra Word'ü kapat
        if doc is not None:
            doc.Close(SaveChanges=0)  # 0 = wdDoNotSaveChanges
        if word is not None:
            word.Quit()

    return pdf_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Kullanım: python word_to_pdf.py <word_dosyasi.docx> [cikti.pdf]")
        sys.exit(1)

    word_file = sys.argv[1]
    pdf_file = sys.argv[2] if len(sys.argv) > 2 else None

    try:
        sonuc = word_to_pdf(word_file, pdf_file)
        print(f"PDF oluşturuldu: {sonuc}")
    except Exception as e:
        print(f"Hata: {e}")
        sys.exit(1)