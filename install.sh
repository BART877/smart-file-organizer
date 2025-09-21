#!/bin/bash
# تثبيت سريع لمنظّم الملفات الذكي
# المطور: Mohammed Alhobishy (Bart877)

echo "🗂️  منظّم الملفات الذكي - التثبيت السريع"
echo "المطور: Mohammed Alhobishy (Bart877)"
echo "=================================================="

# التحقق من وجود Python
if ! command -v python3 &> /dev/null; then
    echo "❌ خطأ: Python 3 غير مثبت"
    echo "يرجى تثبيت Python 3.7 أو أحدث"
    exit 1
fi

echo "✅ تم العثور على Python 3"

# التحقق من وجود pip
if ! command -v pip3 &> /dev/null; then
    echo "❌ خطأ: pip3 غير مثبت"
    exit 1
fi

echo "✅ تم العثور على pip3"

# تثبيت المتطلبات
echo "📦 تثبيت المتطلبات..."
pip3 install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✅ تم تثبيت المتطلبات بنجاح"
else
    echo "❌ فشل في تثبيت المتطلبات"
    exit 1
fi

# إعطاء صلاحيات التنفيذ
chmod +x smart_file_organizer.py
chmod +x demo.py

echo "🎉 تم التثبيت بنجاح!"
echo ""
echo "🚀 للتشغيل:"
echo "  python3 smart_file_organizer.py"
echo ""
echo "🎬 للعرض التوضيحي:"
echo "  python3 demo.py"
echo ""
echo "📖 لمزيد من المعلومات، راجع README.md"