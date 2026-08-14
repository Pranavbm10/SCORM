import os
import json
import shutil
import zipfile
import uuid
import html
from pathlib import Path


# ============================================================
# CONFIGURATION CLASS
# ============================================================

class Config:
    def __init__(self, base_dir):
        self.COURSE_JSON = os.path.join(base_dir, "course.json")
        self.VIDEO_SOURCE_DIR = os.path.join(base_dir, "videos")
        self.BUILD_DIR = os.path.join(base_dir, "scorm_build")
        self.OUTPUT_DIR = os.path.join(base_dir, "output")


# ============================================================
# UTILITY FUNCTIONS
# ============================================================

def clean_directory(directory):
    if os.path.exists(directory):
        shutil.rmtree(directory)
    os.makedirs(directory)


def safe_filename(text):
    text = text.lower()
    allowed = (
        "abcdefghijklmnopqrstuvwxyz"
        "0123456789"
        "_-"
    )
    result = ""
    for char in text:
        if char in allowed:
            result += char
        elif char in " ":
            result += "_"
    return result


def write_file(path, content):
    os.makedirs(
        os.path.dirname(path),
        exist_ok=True
    )
    with open(
        path,
        "w",
        encoding="utf-8"
    ) as file:
        file.write(content)


# ============================================================
# LOAD COURSE
# ============================================================

def load_course(config):
    if not os.path.exists(config.COURSE_JSON):
        raise FileNotFoundError(
            f"Course file not found: {config.COURSE_JSON}"
        )

    with open(
        config.COURSE_JSON,
        "r",
        encoding="utf-8"
    ) as file:
        return json.load(file)


# ============================================================
# VALIDATE COURSE
# ============================================================

def validate_course(course):
    required_fields = [
        "course_id",
        "course_title",
        "sections"
    ]

    for field in required_fields:
        if field not in course:
            raise ValueError(
                f"Missing required course field: {field}"
            )

    if not course["sections"]:
        raise ValueError(
            "Course must contain at least one section."
        )

    for section in course["sections"]:
        if "section_id" not in section:
            raise ValueError("Section ID missing.")
        if "title" not in section:
            raise ValueError("Section title missing.")
        if "subsections" not in section:
            raise ValueError(f"Subsections missing in {section['title']}")

        for subsection in section["subsections"]:
            if "subsection_id" not in subsection:
                raise ValueError("Subsection ID missing.")
            if "title" not in subsection:
                raise ValueError("Subsection title missing.")
            if "lessons" not in subsection:
                raise ValueError(f"Lessons missing in {subsection['title']}")

            for lesson in subsection["lessons"]:
                required_lesson_fields = [
                    "lesson_id",
                    "title",
                    "video"
                ]
                for field in required_lesson_fields:
                    if field not in lesson:
                        raise ValueError(f"Missing lesson field: {field}")


# ============================================================
# FLATTEN LESSONS
# ============================================================

def get_all_lessons(course):
    lessons = []
    for section in course["sections"]:
        for subsection in section["subsections"]:
            for lesson in subsection["lessons"]:
                lesson_copy = dict(lesson)
                lesson_copy["section_id"] = section["section_id"]
                lesson_copy["section_title"] = section["title"]
                lesson_copy["subsection_id"] = subsection["subsection_id"]
                lesson_copy["subsection_title"] = subsection["title"]
                lessons.append(lesson_copy)
    return lessons


# ============================================================
# CREATE DIRECTORIES
# ============================================================

def create_directories(config):
    directories = [
        config.BUILD_DIR,
        os.path.join(config.BUILD_DIR, "css"),
        os.path.join(config.BUILD_DIR, "js"),
        os.path.join(config.BUILD_DIR, "videos")
    ]

    for directory in directories:
        os.makedirs(
            directory,
            exist_ok=True
        )


# ============================================================
# CREATE CSS
# ============================================================

def create_css(config):
    css = """
* {
    box-sizing: border-box;
}
body {
    margin: 0;
    font-family: Arial, Helvetica, sans-serif;
    background: #f4f6f8;
    color: #222;
}
.header {
    background: #1f2937;
    color: white;
    padding: 20px;
}
.header h1 {
    margin: 0;
    font-size: 24px;
}
.layout {
    display: flex;
    min-height: calc(100vh - 80px);
}
/* =========================================================
   LEFT NAVIGATION
   ========================================================= */
.sidebar {
    width: 330px;
    background: white;
    border-right: 1px solid #ddd;
    padding: 20px;
    overflow-y: auto;
}
.sidebar h2 {
    font-size: 18px;
    margin-top: 0;
}
.section {
    margin-bottom: 20px;
}
.section-title {
    font-weight: bold;
    margin-bottom: 8px;
}
.subsection {
    margin-left: 15px;
    margin-bottom: 12px;
}
.subsection-title {
    font-weight: bold;
    font-size: 14px;
    margin-bottom: 5px;
}
.lesson {
    margin-left: 15px;
    padding: 8px;
    cursor: pointer;
    border-radius: 5px;
}
.lesson:hover {
    background: #eef2ff;
}
.lesson.active {
    background: #dbeafe;
    font-weight: bold;
}
.lesson.completed {
    color: #15803d;
}
/* =========================================================
   MAIN CONTENT
   ========================================================= */
.content {
    flex: 1;
    padding: 40px;
    overflow-y: auto;
}
.lesson-header h1 {
    margin-top: 0;
}
.lesson-description {
    color: #555;
}
.video-container {
    margin-top: 30px;
    background: black;
}
video {
    display: block;
    width: 100%;
    max-height: 650px;
}
/* =========================================================
   BUTTONS
   ========================================================= */
.navigation {
    display: flex;
    justify-content: space-between;
    margin-top: 30px;
}
button {
    border: none;
    padding: 12px 22px;
    border-radius: 5px;
    cursor: pointer;
    background: #2563eb;
    color: white;
    font-size: 15px;
}
button:hover {
    background: #1d4ed8;
}
button:disabled {
    background: #9ca3af;
    cursor: not-allowed;
}
/* =========================================================
   PROGRESS
   ========================================================= */
.progress-container {
    margin-top: 20px;
}
.progress-bar {
    height: 15px;
    background: #ddd;
    border-radius: 10px;
    overflow: hidden;
}
.progress {
    height: 100%;
    background: #22c55e;
    width: 0%;
}
.progress-text {
    margin-top: 8px;
    font-size: 14px;
}
.completion-message {
    margin-top: 20px;
    padding: 15px;
    background: #dcfce7;
    color: #166534;
    display: none;
}
@media(max-width: 900px) {
    .sidebar {
        width: 250px;
    }
    .content {
        padding: 20px;
    }
}
"""

    write_file(
        os.path.join(
            config.BUILD_DIR,
            "css",
            "style.css"
        ),
        css
    )


# ============================================================
# CREATE SCORM JAVASCRIPT
# ============================================================

def create_scorm_js(course, config):
    lessons = get_all_lessons(course)
    lesson_data = []

    for index, lesson in enumerate(lessons):
        lesson_data.append({
            "id": lesson["lesson_id"],
            "title": lesson["title"],
            "section": lesson["section_title"],
            "subsection": lesson["subsection_title"],
            "video": "videos/" + lesson["video"],
            "index": index
        })

    lesson_json = json.dumps(
        lesson_data,
        indent=4
    )

    js = f"""
// ============================================================
// SCORM 1.2 API
// ============================================================
var scormAPI = null;
var currentLessonIndex = 0;
var completedLessons = {{}};
var lessons = {lesson_json};

// ============================================================
// FIND SCORM API
// ============================================================
function findSCORMAPI(windowObject) {{
    var attempts = 0;
    while (windowObject && attempts < 10) {{
        try {{
            if (windowObject.API) {{
                return windowObject.API;
            }}
        }} catch (error) {{
            console.log(error);
        }}
        attempts++;
        if (windowObject.parent && windowObject.parent !== windowObject) {{
            windowObject = windowObject.parent;
        }} else {{
            break;
        }}
    }}
    return null;
}}

// ============================================================
// INITIALIZE SCORM
// ============================================================
function initializeSCORM() {{
    scormAPI = findSCORMAPI(window);
    if (!scormAPI) {{
        console.log("SCORM API not available. Running locally.");
        return;
    }}
    var result = scormAPI.LMSInitialize("");
    console.log("SCORM initialized:", result);
    var status = scormAPI.LMSGetValue("cmi.core.lesson_status");
    console.log("Existing status:", status);
    if (status === "" || status === "not attempted") {{
        scormAPI.LMSSetValue("cmi.core.lesson_status", "incomplete");
        scormAPI.LMSCommit("");
    }}
}}

// ============================================================
// SCORM SET VALUE
// ============================================================
function setSCORMValue(element, value) {{
    if (!scormAPI) {{ return; }}
    scormAPI.LMSSetValue(element, String(value));
    scormAPI.LMSCommit("");
}}

// ============================================================
// COMPLETE LESSON
// ============================================================
function completeLesson(lessonIndex) {{
    if (completedLessons[lessonIndex]) {{ return; }}
    completedLessons[lessonIndex] = true;
    updateNavigation();
    updateProgress();
    saveLessonProgress(lessonIndex);
    checkCourseCompletion();
}}

// ============================================================
// SAVE LESSON PROGRESS
// ============================================================
function saveLessonProgress(lessonIndex) {{
    if (!scormAPI) {{ return; }}
    var completed = [];
    for (var i = 0; i < lessons.length; i++) {{
        if (completedLessons[i]) {{
            completed.push(i);
        }}
    }}
    var data = completed.join(",");
    scormAPI.LMSSetValue("cmi.suspend_data", data);
    scormAPI.LMSCommit("");
}}

// ============================================================
// LOAD SAVED PROGRESS
// ============================================================
function loadLessonProgress() {{
    if (!scormAPI) {{ return; }}
    var data = scormAPI.LMSGetValue("cmi.suspend_data");
    if (!data) {{ return; }}
    var values = data.split(",");
    values.forEach(function(value) {{
        var index = parseInt(value);
        if (!isNaN(index)) {{
            completedLessons[index] = true;
        }}
    }});
}}

// ============================================================
// CHECK COURSE COMPLETION
// ============================================================
function checkCourseCompletion() {{
    var completedCount = 0;
    for (var i = 0; i < lessons.length; i++) {{
        if (completedLessons[i]) {{
            completedCount++;
        }}
    }}
    var percentage = (completedCount / lessons.length) * 100;
    document.getElementById("progressBar").style.width = percentage + "%";
    document.getElementById("progressText").innerText = Math.round(percentage) + "% completed";
    
    if (percentage >= {course.get("completion_percentage", 90)}) {{
        document.getElementById("completionMessage").style.display = "block";
        setSCORMValue("cmi.core.lesson_status", "completed");
    }} else {{
        setSCORMValue("cmi.core.lesson_status", "incomplete");
    }}
}}

// ============================================================
// UPDATE NAVIGATION
// ============================================================
function updateNavigation() {{
    var buttons = document.querySelectorAll(".lesson");
    buttons.forEach(function(button, index) {{
        if (completedLessons[index]) {{
            button.classList.add("completed");
            button.innerText = "✓ " + lessons[index].title;
        }}
    }});
}}

// ============================================================
// LOAD LESSON
// ============================================================
function loadLesson(lessonIndex) {{
    if (lessonIndex < 0 || lessonIndex >= lessons.length) {{ return; }}
    currentLessonIndex = lessonIndex;
    var lesson = lessons[lessonIndex];
    
    document.getElementById("lessonTitle").innerText = lesson.title;
    document.getElementById("lessonSection").innerText = lesson.section + " → " + lesson.subsection;
    document.getElementById("lessonVideo").src = lesson.video;
    document.getElementById("lessonVideo").load();
    
    document.querySelectorAll(".lesson").forEach(function(button, index) {{
        button.classList.remove("active");
        if (index === lessonIndex) {{
            button.classList.add("active");
        }}
    }});
    
    document.getElementById("previousButton").disabled = (lessonIndex === 0);
    document.getElementById("nextButton").disabled = (lessonIndex === lessons.length - 1);
    
    if (completedLessons[lessonIndex]) {{
        document.getElementById("lessonStatus").innerText = "Completed";
    }} else {{
        document.getElementById("lessonStatus").innerText = "Not Completed";
    }}
}}

// ============================================================
// NEXT LESSON
// ============================================================
function nextLesson() {{
    if (currentLessonIndex < lessons.length - 1) {{
        loadLesson(currentLessonIndex + 1);
    }}
}}

// ============================================================
// PREVIOUS LESSON
// ============================================================
function previousLesson() {{
    if (currentLessonIndex > 0) {{
        loadLesson(currentLessonIndex - 1);
    }}
}}

// ============================================================
// VIDEO TRACKING
// ============================================================
function setupVideoTracking() {{
    var video = document.getElementById("lessonVideo");
    video.addEventListener("timeupdate", function() {{
        if (!video.duration) {{ return; }}
        var percentage = (video.currentTime / video.duration) * 100;
        if (percentage >= 90) {{
            completeLesson(currentLessonIndex);
        }}
    }});
}}

// ============================================================
// SCORM FINISH
// ============================================================
function finishSCORM() {{
    if (!scormAPI) {{ return; }}
    try {{
        scormAPI.LMSCommit("");
        scormAPI.LMSFinish("");
    }} catch(error) {{
        console.log(error);
    }}
}}

// ============================================================
// INITIALIZATION
// ============================================================
document.addEventListener("DOMContentLoaded", function() {{
    initializeSCORM();
    loadLessonProgress();
    loadLesson(0);
    setupVideoTracking();
    updateNavigation();
    updateProgress();
}});

// ============================================================
// PROGRESS
// ============================================================
function updateProgress() {{
    var completed = 0;
    for (var i = 0; i < lessons.length; i++) {{
        if (completedLessons[i]) {{
            completed++;
        }}
    }}
    var percentage = (completed / lessons.length) * 100;
    document.getElementById("progressBar").style.width = percentage + "%";
    document.getElementById("progressText").innerText = Math.round(percentage) + "% completed";
}}

// ============================================================
// BROWSER CLOSE
// ============================================================
window.addEventListener("beforeunload", function() {{
    finishSCORM();
}});
"""
    write_file(
        os.path.join(
            config.BUILD_DIR,
            "js",
            "scorm.js"
        ),
        js
    )


# ============================================================
# CREATE INDEX HTML
# ============================================================

def create_index_html(course, config):
    course_title = html.escape(course["course_title"])
    navigation = ""
    lesson_counter = 0

    for section in course["sections"]:
        navigation += f"""
        <div class="section">
            <div class="section-title">
                {html.escape(section["title"])}
            </div>
        """
        for subsection in section["subsections"]:
            navigation += f"""
            <div class="subsection">
                <div class="subsection-title">
                    {html.escape(subsection["title"])}
                </div>
            """
            for lesson in subsection["lessons"]:
                navigation += f"""
                <div
                    class="lesson"
                    onclick="loadLesson({lesson_counter})"
                >
                    {html.escape(lesson["title"])}
                </div>
                """
                lesson_counter += 1
            navigation += """
            </div>
            """
        navigation += """
        </div>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{course_title}</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
<div class="header">
    <h1>{course_title}</h1>
</div>
<div class="layout">
    <!-- =====================================================
         SIDEBAR
         ===================================================== -->
    <div class="sidebar">
        <h2>Course Content</h2>
        {navigation}
    </div>

    <!-- =====================================================
         CONTENT
         ===================================================== -->
    <div class="content">
        <div class="lesson-header">
            <h1 id="lessonTitle">Loading...</h1>
            <p id="lessonSection" class="lesson-description"></p>
            <p>
                Status:
                <strong id="lessonStatus">Not Completed</strong>
            </p>
        </div>

        <!-- VIDEO -->
        <div class="video-container">
            <video
                id="lessonVideo"
                controls
                preload="metadata"
            >
                Your browser does not support HTML5 video.
            </video>
        </div>

        <!-- PROGRESS -->
        <div class="progress-container">
            <div class="progress-bar">
                <div id="progressBar" class="progress"></div>
            </div>
            <div id="progressText" class="progress-text">
                0% completed
            </div>
        </div>

        <!-- COMPLETION -->
        <div id="completionMessage" class="completion-message">
            Congratulations! You have completed the course.
        </div>

        <!-- NAVIGATION -->
        <div class="navigation">
            <button id="previousButton" onclick="previousLesson()">
                Previous
            </button>
            <button id="nextButton" onclick="nextLesson()">
                Next
            </button>
        </div>
    </div>
</div>
<script src="js/scorm.js"></script>
</body>
</html>
"""
    write_file(
        os.path.join(
            config.BUILD_DIR,
            "index.html"
        ),
        html_content
    )


# ============================================================
# CREATE SCORM MANIFEST
# ============================================================

def create_manifest(course, config):
    package_id = str(uuid.uuid4())
    course_title = html.escape(course["course_title"])
    lessons = get_all_lessons(course)

    files = """
            <file href="index.html"/>
            <file href="css/style.css"/>
            <file href="js/scorm.js"/>
    """

    for lesson in lessons:
        files += f"""
            <file href="videos/{html.escape(lesson["video"])}"/>
        """

    manifest = f"""<?xml version="1.0" encoding="UTF-8"?>
<manifest
    identifier="{package_id}"
    version="1.0"
    xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2"
    xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2"
    xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
    xsi:schemaLocation="
        http://www.imsproject.org/xsd/imscp_rootv1p1p2
        http://www.imsglobal.org/xsd/imscp_rootv1p1p2.xsd
        http://www.adlnet.org/xsd/adlcp_rootv1p2
        http://www.imsglobal.org/xsd/adlcp_rootv1p2.xsd
    "
>
    <metadata>
        <schema>ADL SCORM</schema>
        <schemaversion>1.2</schemaversion>
    </metadata>
    <organizations default="ORG-1">
        <organization identifier="ORG-1">
            <title>{course_title}</title>
            <item identifier="ITEM-1" identifierref="RES-1">
                <title>{course_title}</title>
            </item>
        </organization>
    </organizations>
    <resources>
        <resource
            identifier="RES-1"
            type="webcontent"
            adlcp:scormtype="sco"
            href="index.html"
        >
            {files}
        </resource>
    </resources>
</manifest>
"""
    write_file(
        os.path.join(
            config.BUILD_DIR,
            "imsmanifest.xml"
        ),
        manifest
    )


# ============================================================
# COPY VIDEOS
# ============================================================

def copy_videos(course, config):
    lessons = get_all_lessons(course)
    destination_dir = os.path.join(config.BUILD_DIR, "videos")

    for lesson in lessons:
        source = os.path.join(
            config.VIDEO_SOURCE_DIR,
            lesson["video"]
        )

        if not os.path.exists(source):
            raise FileNotFoundError(
                f"Video not found: {source}"
            )

        destination = os.path.join(
            destination_dir,
            lesson["video"]
        )

        shutil.copy2(
            source,
            destination
        )
        print(f"Copied video: {lesson['video']}")


# ============================================================
# CREATE ZIP
# ============================================================

def create_zip(course, config):
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    zip_name = safe_filename(course["course_title"]) + "_SCORM.zip"
    output_zip = os.path.join(config.OUTPUT_DIR, zip_name)

    if os.path.exists(output_zip):
        os.remove(output_zip)

    with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for root, directories, files in os.walk(config.BUILD_DIR):
            for file in files:
                full_path = os.path.join(root, file)
                relative_path = os.path.relpath(full_path, config.BUILD_DIR)
                zip_file.write(full_path, relative_path)

    return output_zip


# ============================================================
# START / MICROSERVICE GENERATOR
# ============================================================

def generate(base_dir):
    """
    Called by the FastAPI route to execute the generation process 
    entirely inside a unique, temporary workspace (base_dir).
    """
    print(f"\n--- Starting SCORM Generation in {base_dir} ---")
    
    # 1. Initialize config with the unique base directory
    config = Config(base_dir)

    # 2. Load and validate
    print("Loading course configuration...")
    course = load_course(config)
    print("Validating course...")
    validate_course(course)

    # 3. Create file structure
    print("Creating SCORM directories...")
    clean_directory(config.BUILD_DIR)
    create_directories(config)

    # 4. Generate assets
    print("Creating CSS...")
    create_css(config)
    
    print("Creating JavaScript...")
    create_scorm_js(course, config)
    
    print("Creating HTML...")
    create_index_html(course, config)
    
    print("Creating SCORM manifest...")
    create_manifest(course, config)

    # 5. Process media
    print("Copying videos...")
    copy_videos(course, config)

    # 6. Package and clean up
    print("Creating SCORM ZIP...")
    output_zip = create_zip(course, config)
    
    print("Cleaning build directory...")
    shutil.rmtree(config.BUILD_DIR)
    
    print(f"SCORM Package generated at: {output_zip}")
    print("-------------------------------------------\n")
    
    return output_zip