#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
منظّم الملفات الذكي - يراقب مجلد التنزيلات ويصنف الملفات تلقائياً حسب النوع والتاريخ مع إمكانية استعادة الملفات المكررة

المطور: Mohammed Alhobishy (Bart877)
"""

import os
import shutil
import time
import hashlib
import json
from datetime import datetime
from pathlib import Path
from collections import defaultdict

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
except ImportError:
    print("❌ خطأ: مكتبة watchdog غير مثبتة")
    print("قم بتثبيتها باستخدام: pip install watchdog")
    exit(1)

import logging

# إعداد نظام السجل
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('file_organizer.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class FileOrganizer(FileSystemEventHandler):
    """معالج الأحداث لتنظيم الملفات تلقائياً"""
    
    def __init__(self, watch_folder, organized_folder):
        self.watch_folder = Path(watch_folder)
        self.organized_folder = Path(organized_folder)
        self.duplicates_folder = self.organized_folder / "الملفات_المكررة"
        
        # قاموس تصنيف الملفات
        self.file_categories = {
            'الصور': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp', '.svg'],
            'الفيديو': ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v'],
            'الصوت': ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a', '.wma'],
            'المستندات': ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt', '.pages'],
            'جداول_البيانات': ['.xlsx', '.xls', '.csv', '.ods', '.numbers'],
            'العروض_التقديمية': ['.pptx', '.ppt', '.key', '.odp'],
            'الضغط': ['.zip', '.rar', '.7z', '.tar', '.gz', '.bz2'],
            'البرامج': ['.exe', '.msi', '.deb', '.dmg', '.app', '.apk'],
            'الكود': ['.py', '.js', '.html', '.css', '.java', '.cpp', '.c', '.php', '.json', '.xml'],
            'الخطوط': ['.ttf', '.otf', '.woff', '.woff2', '.eot']
        }
        
        self.file_hashes = {}
        self.load_file_hashes()
        
        # إنشاء المجلدات الأساسية
        self.create_directories()
        
        logging.info(f"تم بدء مراقبة المجلد: {self.watch_folder}")
    
    def create_directories(self):
        """إنشاء هيكل المجلدات المنظمة"""
        self.organized_folder.mkdir(exist_ok=True)
        self.duplicates_folder.mkdir(exist_ok=True)
        
        for category in self.file_categories.keys():
            (self.organized_folder / category).mkdir(exist_ok=True)
        
        # مجلد الملفات الأخرى
        (self.organized_folder / "أخرى").mkdir(exist_ok=True)
        
        logging.info("تم إنشاء هيكل المجلدات المنظمة")
    
    def get_file_hash(self, file_path):
        """حساب hash للملف للكشف عن المكررات"""
        try:
            hasher = hashlib.md5()
            with open(file_path, 'rb') as file:
                buf = file.read(65536)  # قراءة بقطع 64KB
                while len(buf) > 0:
                    hasher.update(buf)
                    buf = file.read(65536)
            return hasher.hexdigest()
        except Exception as e:
            logging.error(f"خطأ في حساب hash للملف {file_path}: {e}")
            return None
    
    def load_file_hashes(self):
        """تحميل قاعدة بيانات hash الملفات"""
        hash_file = self.organized_folder / "file_hashes.json"
        if hash_file.exists():
            try:
                with open(hash_file, 'r', encoding='utf-8') as f:
                    self.file_hashes = json.load(f)
                logging.info(f"تم تحميل {len(self.file_hashes)} hash من قاعدة البيانات")
            except Exception as e:
                logging.error(f"خطأ في تحميل قاعدة بيانات hash: {e}")
                self.file_hashes = {}
    
    def save_file_hashes(self):
        """حفظ قاعدة بيانات hash الملفات"""
        hash_file = self.organized_folder / "file_hashes.json"
        try:
            with open(hash_file, 'w', encoding='utf-8') as f:
                json.dump(self.file_hashes, f, ensure_ascii=False, indent=2)
            logging.info("تم حفظ قاعدة بيانات hash")
        except Exception as e:
            logging.error(f"خطأ في حفظ قاعدة بيانات hash: {e}")
    
    def get_file_category(self, file_path):
        """تحديد تصنيف الملف بناءً على امتداده"""
        extension = Path(file_path).suffix.lower()
        
        for category, extensions in self.file_categories.items():
            if extension in extensions:
                return category
        
        return "أخرى"
    
    def create_date_folder(self, category_folder, file_path):
        """إنشاء مجلد بناءً على تاريخ الملف"""
        try:
            # الحصول على تاريخ إنشاء الملف
            stat = os.stat(file_path)
            creation_time = datetime.fromtimestamp(stat.st_ctime)
            
            year = creation_time.strftime("%Y")
            month = creation_time.strftime("%m-%B")
            
            date_folder = category_folder / year / month
            date_folder.mkdir(parents=True, exist_ok=True)
            
            return date_folder
            
        except Exception as e:
            logging.error(f"خطأ في إنشاء مجلد التاريخ: {e}")
            return category_folder
    
    def handle_duplicate(self, file_path, existing_path):
        """التعامل مع الملفات المكررة"""
        file_name = Path(file_path).name
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # نقل الملف المكرر إلى مجلد الملفات المكررة
        duplicate_name = f"{timestamp}_{file_name}"
        duplicate_path = self.duplicates_folder / duplicate_name
        
        try:
            shutil.move(str(file_path), str(duplicate_path))
            logging.info(f"تم نقل الملف المكرر: {file_name} → {duplicate_name}")
            
            # حفظ معلومات الملف المكرر
            self.save_duplicate_info(duplicate_path, existing_path, file_path)
            
        except Exception as e:
            logging.error(f"خطأ في نقل الملف المكرر {file_name}: {e}")
    
    def save_duplicate_info(self, duplicate_path, existing_path, original_path):
        """حفظ معلومات الملفات المكررة للاستعادة لاحقاً"""
        duplicates_info_file = self.duplicates_folder / "duplicates_info.json"
        
        info = {
            'duplicate_file': str(duplicate_path),
            'existing_file': str(existing_path),
            'original_location': str(original_path),
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            if duplicates_info_file.exists():
                with open(duplicates_info_file, 'r', encoding='utf-8') as f:
                    duplicates_data = json.load(f)
            else:
                duplicates_data = []
            
            duplicates_data.append(info)
            
            with open(duplicates_info_file, 'w', encoding='utf-8') as f:
                json.dump(duplicates_data, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            logging.error(f"خطأ في حفظ معلومات الملف المكرر: {e}")
    
    def organize_file(self, file_path):
        """تنظيم ملف واحد"""
        if not os.path.isfile(file_path):
            return
        
        try:
            # حساب hash الملف
            file_hash = self.get_file_hash(file_path)
            if not file_hash:
                return
            
            # فحص إذا كان الملف مكرراً
            if file_hash in self.file_hashes:
                existing_path = self.file_hashes[file_hash]
                if os.path.exists(existing_path):
                    logging.info(f"تم العثور على ملف مكرر: {Path(file_path).name}")
                    self.handle_duplicate(file_path, existing_path)
                    return
            
            # تحديد التصنيف
            category = self.get_file_category(file_path)
            category_folder = self.organized_folder / category
            
            # إنشاء مجلد التاريخ
            target_folder = self.create_date_folder(category_folder, file_path)
            
            # نقل الملف
            file_name = Path(file_path).name
            target_path = target_folder / file_name
            
            # التأكد من عدم وجود ملف بنفس الاسم
            counter = 1
            original_target = target_path
            while target_path.exists():
                stem = original_target.stem
                suffix = original_target.suffix
                target_path = target_folder / f"{stem}_{counter}{suffix}"
                counter += 1
            
            shutil.move(str(file_path), str(target_path))
            
            # حفظ hash الملف
            self.file_hashes[file_hash] = str(target_path)
            
            logging.info(f"تم تنظيم الملف: {file_name} → {category}/{target_folder.name}")
            
        except Exception as e:
            logging.error(f"خطأ في تنظيم الملف {file_path}: {e}")
    
    def on_created(self, event):
        """معالج إنشاء ملف جديد"""
        if not event.is_directory:
            # انتظار قليل للتأكد من انتهاء النسخ
            time.sleep(1)
            self.organize_file(event.src_path)
            self.save_file_hashes()
    
    def on_modified(self, event):
        """معالج تعديل الملف"""
        if not event.is_directory:
            # قد يكون الملف قيد النسخ
            time.sleep(1)
            if os.path.exists(event.src_path):
                self.organize_file(event.src_path)
                self.save_file_hashes()
    
    def organize_existing_files(self):
        """تنظيم الملفات الموجودة مسبقاً في المجلد"""
        logging.info("بدء تنظيم الملفات الموجودة...")
        
        files_organized = 0
        for file_path in self.watch_folder.rglob('*'):
            if file_path.is_file():
                self.organize_file(str(file_path))
                files_organized += 1
        
        self.save_file_hashes()
        logging.info(f"تم تنظيم {files_organized} ملف موجود مسبقاً")
    
    def restore_duplicate(self, duplicate_file_path):
        """استعادة ملف مكرر إلى موقعه الأصلي"""
        duplicates_info_file = self.duplicates_folder / "duplicates_info.json"
        
        if not duplicates_info_file.exists():
            logging.warning("لا توجد معلومات عن الملفات المكررة")
            return False
        
        try:
            with open(duplicates_info_file, 'r', encoding='utf-8') as f:
                duplicates_data = json.load(f)
            
            for entry in duplicates_data:
                if entry['duplicate_file'] == str(duplicate_file_path):
                    # استعادة الملف
                    original_location = entry['original_location']
                    restore_path = Path(original_location)
                    restore_path.parent.mkdir(parents=True, exist_ok=True)
                    
                    shutil.move(str(duplicate_file_path), str(restore_path))
                    logging.info(f"تم استعادة الملف المكرر: {restore_path.name}")
                    
                    # إزالة المعلومات من قاعدة البيانات
                    duplicates_data.remove(entry)
                    with open(duplicates_info_file, 'w', encoding='utf-8') as f:
                        json.dump(duplicates_data, f, ensure_ascii=False, indent=2)
                    
                    return True
            
            logging.warning(f"لم يتم العثور على معلومات الاستعادة للملف: {duplicate_file_path}")
            return False
            
        except Exception as e:
            logging.error(f"خطأ في استعادة الملف المكرر: {e}")
            return False

class SmartFileManager:
    """مدير الملفات الذكي الرئيسي"""
    
    def __init__(self, watch_folder=None, organized_folder=None):
        # مجلد التنزيلات الافتراضي
        if watch_folder is None:
            watch_folder = str(Path.home() / "Downloads")
        
        # مجلد التنظيم الافتراضي
        if organized_folder is None:
            organized_folder = str(Path.home() / "منظم_الملفات")
        
        self.watch_folder = watch_folder
        self.organized_folder = organized_folder
        self.organizer = FileOrganizer(watch_folder, organized_folder)
        self.observer = Observer()
    
    def start_monitoring(self):
        """بدء مراقبة المجلد"""
        try:
            # تنظيم الملفات الموجودة مسبقاً
            self.organizer.organize_existing_files()
            
            # بدء المراقبة المستمرة
            self.observer.schedule(
                self.organizer, 
                self.watch_folder, 
                recursive=True
            )
            self.observer.start()
            
            logging.info("تم بدء المراقبة المستمرة للملفات")
            logging.info("اضغط Ctrl+C للتوقف...")
            
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                self.stop_monitoring()
                
        except Exception as e:
            logging.error(f"خطأ في بدء المراقبة: {e}")
    
    def stop_monitoring(self):
        """إيقاف مراقبة المجلد"""
        self.observer.stop()
        self.observer.join()
        self.organizer.save_file_hashes()
        logging.info("تم إيقاف المراقبة")
    
    def get_statistics(self):
        """الحصول على إحصائيات التنظيم"""
        stats = {
            'الملفات_المنظمة': len(self.organizer.file_hashes),
            'التصنيفات': {}
        }
        
        for category in self.organizer.file_categories.keys():
            category_folder = Path(self.organized_folder) / category
            if category_folder.exists():
                file_count = len(list(category_folder.rglob('*'))) - len(list(category_folder.rglob('*/')))
                stats['التصنيفات'][category] = file_count
        
        # عدد الملفات المكررة
        duplicates_folder = Path(self.organized_folder) / "الملفات_المكررة"
        if duplicates_folder.exists():
            duplicate_count = len([f for f in duplicates_folder.rglob('*') if f.is_file() and f.name != 'duplicates_info.json'])
            stats['الملفات_المكررة'] = duplicate_count
        
        return stats
    
    def list_duplicates(self):
        """عرض قائمة بالملفات المكررة"""
        duplicates_info_file = Path(self.organized_folder) / "الملفات_المكررة" / "duplicates_info.json"
        
        if not duplicates_info_file.exists():
            return []
        
        try:
            with open(duplicates_info_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logging.error(f"خطأ في قراءة معلومات الملفات المكررة: {e}")
            return []

def main():
    """الدالة الرئيسية"""
    print("=" * 60)
    print("🗂️  منظّم الملفات الذكي")
    print("المطور: Mohammed Alhobishy (Bart877)")
    print("=" * 60)
    
    # إنشاء مدير الملفات
    manager = SmartFileManager()
    
    while True:
        print("\n📋 اختر العملية:")
        print("1. بدء المراقبة المستمرة")
        print("2. تنظيم الملفات الموجودة فقط")
        print("3. عرض الإحصائيات")
        print("4. عرض الملفات المكررة")
        print("5. استعادة ملف مكرر")
        print("6. الخروج")
        
        try:
            choice = input("\n🔢 أدخل اختيارك (1-6): ").strip()
            
            if choice == '1':
                manager.start_monitoring()
                
            elif choice == '2':
                manager.organizer.organize_existing_files()
                print("✅ تم تنظيم الملفات الموجودة")
                
            elif choice == '3':
                stats = manager.get_statistics()
                print("\n📊 إحصائيات التنظيم:")
                print(f"إجمالي الملفات المنظمة: {stats['الملفات_المنظمة']}")
                print("\nتوزيع الملفات حسب التصنيف:")
                for category, count in stats['التصنيفات'].items():
                    if count > 0:
                        print(f"  {category}: {count} ملف")
                
                if 'الملفات_المكررة' in stats:
                    print(f"\n🔄 الملفات المكررة: {stats['الملفات_المكررة']}")
                
            elif choice == '4':
                duplicates = manager.list_duplicates()
                if duplicates:
                    print("\n🔄 الملفات المكررة:")
                    for i, dup in enumerate(duplicates, 1):
                        print(f"{i}. {Path(dup['duplicate_file']).name}")
                        print(f"   الملف الأصلي: {dup['existing_file']}")
                        print(f"   التاريخ: {dup['timestamp'][:19]}")
                else:
                    print("✅ لا توجد ملفات مكررة")
                
            elif choice == '5':
                duplicates = manager.list_duplicates()
                if duplicates:
                    print("\n🔄 الملفات المكررة المتاحة للاستعادة:")
                    for i, dup in enumerate(duplicates, 1):
                        print(f"{i}. {Path(dup['duplicate_file']).name}")
                    
                    try:
                        index = int(input("أدخل رقم الملف للاستعادة: ")) - 1
                        if 0 <= index < len(duplicates):
                            duplicate_path = duplicates[index]['duplicate_file']
                            if manager.organizer.restore_duplicate(duplicate_path):
                                print("✅ تم استعادة الملف بنجاح")
                            else:
                                print("❌ فشل في استعادة الملف")
                        else:
                            print("❌ رقم غير صحيح")
                    except ValueError:
                        print("❌ يجب إدخال رقم صحيح")
                else:
                    print("✅ لا توجد ملفات مكررة للاستعادة")
                
            elif choice == '6':
                print("👋 شكراً لاستخدام منظّم الملفات الذكي!")
                break
                
            else:
                print("❌ اختيار غير صحيح، يرجى المحاولة مرة أخرى")
                
        except KeyboardInterrupt:
            print("\n👋 تم الخروج من البرنامج")
            break
        except Exception as e:
            logging.error(f"خطأ في التطبيق الرئيسي: {e}")
            print(f"❌ حدث خطأ: {e}")

if __name__ == "__main__":
    main()