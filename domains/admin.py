from django.contrib import admin
from .models import Domain, Course, Module, Lesson, LessonProgress



class CourseInline(admin.TabularInline):
    model = Course
    extra = 1
    fields = ('title', 'order', 'is_active')
    show_change_link = True


class ModuleInline(admin.TabularInline):
    model = Module
    extra = 1
    fields = ('title', 'order')
    show_change_link = True


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 1
    fields = ('title', 'video_embed_url', 'duration_minutes', 'order')
    show_change_link = True


@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'get_courses_count', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'slug', 'description')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [CourseInline]

    def get_courses_count(self, obj):
        return obj.courses.count()
    get_courses_count.short_description = 'Courses'


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'domain', 'order', 'is_active', 'get_modules_count', 'created_at')
    list_filter = ('domain', 'is_active', 'created_at')
    search_fields = ('title', 'description', 'domain__name')
    list_editable = ('order', 'is_active')
    inlines = [ModuleInline]

    def get_modules_count(self, obj):
        return obj.modules.count()
    get_modules_count.short_description = 'Modules'


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'get_domain', 'order', 'get_lessons_count', 'created_at')
    list_filter = ('course__domain', 'course')
    search_fields = ('title', 'course__title', 'course__domain__name')
    list_editable = ('order',)
    inlines = [LessonInline]

    def get_domain(self, obj):
        return obj.course.domain.name
    get_domain.short_description = 'Domain'

    def get_lessons_count(self, obj):
        return obj.lessons.count()
    get_lessons_count.short_description = 'Lessons'


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ('title', 'module', 'get_course', 'duration_minutes', 'order', 'created_at')
    list_filter = ('module__course__domain', 'module__course')
    search_fields = ('title', 'module__title', 'module__course__title')
    list_editable = ('order', 'duration_minutes')

    def get_course(self, obj):
        return obj.module.course.title
    get_course.short_description = 'Course'


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ('student', 'lesson', 'is_completed', 'completed_at')
    list_filter = ('is_completed', 'completed_at')
    search_fields = ('student__username', 'student__email', 'lesson__title')

