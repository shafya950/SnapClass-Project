from typing import TypedDict,Optional,cast
from src.database.config import supabase
import bcrypt

class Teacher(TypedDict):
    username:str
    password: str
    name: str
    
class Student(TypedDict):
    student_id:int
    name: str
    face_embedding:Optional[list]
    voice_embedding: Optional[list]
    
    
class SubjectDict(TypedDict):
    subject_id: int
    subject_code: str
    name: str
    section: str

class StudentSubjectRow(TypedDict):
    student_id: int
    subject_id: int
    subjects: SubjectDict | list[SubjectDict]

def hash_pass(pwd :str) -> str:
    return bcrypt.hashpw(pwd.encode(),bcrypt.gensalt()).decode()

def check_pass(pwd:str,hashed:str) -> bool:
    return bcrypt.checkpw(pwd.encode(),hashed.encode())

def check_teacher_exists(username:str) -> bool:
    #check for unique username , return false when username is already taken
    response = supabase.table("teachers").select("username").eq("username",username).execute()
    return len(response.data)>0

def create_teacher(username:str,password:str,name:str) ->list[Teacher]:
    data = {"username":username,"password":hash_pass(password),"name":name}
    response=supabase.table("teachers").insert(data).execute()
    return cast(list[Teacher],response.data)


def teacher_login(username:str,password:str) ->Optional[Teacher]:
    response = supabase.table("teachers").select("*").eq("username",username).execute()
    if response.data:
        teacher = cast(Teacher,response.data[0])
        if check_pass(password, teacher['password']):
            return teacher
    return None

def get_all_students() ->list[Student]:
    response= supabase.table('students').select("*").execute()
    return cast(list[Student],response.data)

def create_student(new_name:str,face_embedding:Optional[list]= None,voice_embedding:Optional[list]=None):
    data = {'name': new_name,'face_embedding': face_embedding,"voice_embedding": voice_embedding}
    response = supabase.table('students').insert(data).execute()
    return cast(list[Student] ,response.data)
    
def create_subject(subject_code,name,section,teacher_id):
    data = {"subject_code": subject_code,"name":name,"section": section,"teacher_id":teacher_id}
    response = supabase.table("subjects").insert(data).execute()
    return response.data

def get_teacher_subjects(teacher_id):
    response = supabase.table('subjects').select("*,subject_student(count),attendance_logs(timestamp)").eq("teacher_id",teacher_id).execute()
    subjects = cast(list[dict],response.data)
    
    for sub in subjects:
        sub['total_students'] = sub.get("subject_student",[{}])[0].get('count',0) if sub.get('subject_student') else 0
        attendance = sub.get('attendance_logs',[])
        unique_sessions = len(set(log['timestamp'] for log in attendance))
        sub['total_classes'] = unique_sessions
        
        sub.pop('subject_student', None)
        sub.pop('attendance_logs', None)
    
    return subjects

def enroll_student_to_subject(student_id,subject_id):
    data = {'student_id': student_id,'subject_id': subject_id}
    response = supabase.table('subject_student').insert(data).execute()
    return response.data

def unenroll_student_to_subject(student_id,subject_id):
    response = supabase.table('subject_student').delete().eq('student_id',student_id).eq('subject_id',subject_id).execute()
    return response.data


def get_student_subjects(student_id:str) -> list[StudentSubjectRow] :
    response = supabase.table('subject_student').select('*,subjects(*)').eq('student_id',student_id).execute()
    return cast(list[StudentSubjectRow],response.data)


class AttendanceLog(TypedDict):
    student_id: int
    subject_id: int
    is_present: bool
    timestamp: str

def get_student_attendance(student_id: str) -> list[AttendanceLog]:
    response = supabase.table('attendance_logs').select('*,subjects(*)').eq('student_id', student_id).execute()
    return cast(list[AttendanceLog], response.data)

def create_attendance(logs):
    response = supabase.table('attendance_logs').insert(logs).execute()
    return response.data

def get_attendance_for_teacher(teacher_id):
    response = supabase.table('attendance_logs').select("*, subjects!inner(*)").eq('subjects.teacher_id',teacher_id).execute()
    return response.data