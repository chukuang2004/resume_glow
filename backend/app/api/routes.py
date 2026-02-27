"""API路由"""
import os
import uuid
import time
from typing import Optional
from urllib.parse import quote
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status, Body
from fastapi.responses import FileResponse, StreamingResponse
from app.models.schemas import (
    InitResponse,
    StatusResponse,
    ApiResponse,
    RadarData,
    ScoreDetails,
    InterviewInfo
)
from app.models.state import create_initial_state
from app.services.redis_service import redis_service
from app.services.file_parser import FileParser
from app.workflow.graph import workflow_app
from app.workflow.state import WorkflowState
from app.workflow.nodes import router_node, interview_node, polishing_node
from app.core.config import settings
from app.utils.exceptions import StateNotFoundError, FileParseError
from app.core.logger import logger
from app.services.file_generator import file_generator
import asyncio
from io import BytesIO

router = APIRouter(prefix="/api/v1/resume", tags=["resume"])


async def process_file_background(
    thread_id: str,
    file_content: bytes,
    filename: str,
    jd_content: str
):
    """
    后台处理文件（异步执行，不阻塞API）
    
    Args:
        thread_id: 任务ID
        file_content: 文件内容
        filename: 文件名
        jd_content: JD内容
    """
    try:
        logger.info(f"[后台任务] 开始处理文件: {thread_id}")
        
        # 1. 保存文件到磁盘
        file_type = FileParser.get_file_type(filename)
        file_path = FileParser.save_uploaded_file(
            file_content,
            f"{thread_id}.{file_type}",
            settings.UPLOAD_DIR
        )
        
        try:
            # 2. 解析文件（可能较慢）
            step_start = time.time()
            resume_text = FileParser.parse_file(file_path, file_type)
            logger.info(f"[后台任务] 文件解析完成: {len(resume_text)} 字符，耗时: {time.time() - step_start:.2f}秒")
        except Exception as e:
            logger.error(f"[后台任务] 文件解析失败: {str(e)}")
            
            # 构建用户友好的错误信息
            error_message = str(e)
            if "扫描件" in error_message or "图片PDF" in error_message:
                error_type = "SCANNED_PDF"
                user_message = "无法解析扫描件PDF"
                solution = "请上传可复制的文本型PDF（使用Word另存为PDF，而非扫描图片），或上传DOCX/TXT格式"
            elif "内容为空" in error_message:
                error_type = "EMPTY_FILE"
                user_message = "文件内容为空"
                solution = "请检查文件是否包含有效文本内容，尝试重新保存后上传"
            elif "不支持的文件格式" in error_message:
                error_type = "UNSUPPORTED_FORMAT"
                user_message = "不支持的文件格式"
                solution = "请上传 PDF、DOCX 或 TXT 格式的文件"
            else:
                error_type = "PARSE_ERROR"
                user_message = "文件解析失败"
                solution = "请检查文件是否损坏，或尝试转换为其他格式后重新上传"
            
            # 更新状态为错误，包含结构化错误信息
            error_state = {
                "thread_id": thread_id,
                "resume_raw": "",
                "jd_content": jd_content,
                "status": "ERROR",
                "error_info": {
                    "type": error_type,
                    "message": user_message,
                    "detail": error_message,
                    "solution": solution
                },
                "edit_summary": f"[{error_type}] {user_message}: {error_message}"
            }
            redis_service.save_state(error_state)
            return  # 立即停止执行，不继续后续逻辑
        finally:
            # 3. 清理临时文件
            if os.path.exists(file_path):
                os.remove(file_path)
        
        # 4. 创建初始状态
        initial_state = create_initial_state(thread_id, resume_text, jd_content)
        
        # 5. 保存状态到Redis
        try:
            step_start = time.time()
            redis_service.save_state(initial_state)
            logger.info(f"[后台任务] 状态保存到Redis完成，耗时: {time.time() - step_start:.2f}秒")
        except Exception as e:
            logger.error(f"[后台任务] 保存状态到Redis失败: {str(e)}")
            # 更新状态为错误
            error_state = {
                "thread_id": thread_id,
                "resume_raw": resume_text,
                "jd_content": jd_content,
                "status": "ERROR",
                "edit_summary": f"保存状态失败: {str(e)}"
            }
            redis_service.save_state(error_state)
            return
        
        # 6. 启动工作流
        try:
            from app.workflow.graph import run_workflow_async
            workflow_state = WorkflowState(**initial_state)
            task = asyncio.create_task(run_workflow_async(workflow_state))
            def handle_task_error(task):
                try:
                    task.result()
                except Exception as e:
                    logger.error(f"[后台任务] 工作流执行失败: {str(e)}", exc_info=True)
                    # 更新状态为错误
                    error_state = redis_service.get_state(thread_id)
                    if error_state:
                        error_state["status"] = "ERROR"
                        error_state["edit_summary"] = f"工作流执行失败: {str(e)}"
                        redis_service.save_state(error_state)
            task.add_done_callback(handle_task_error)
            logger.info(f"[后台任务] 工作流任务已启动: {thread_id}")
        except Exception as e:
            logger.error(f"[后台任务] 启动工作流失败: {str(e)}", exc_info=True)
            # 更新状态为错误
            error_state = redis_service.get_state(thread_id)
            if error_state:
                error_state["status"] = "ERROR"
                error_state["edit_summary"] = f"启动工作流失败: {str(e)}"
                redis_service.save_state(error_state)
        
        logger.info(f"[后台任务] 文件处理完成: {thread_id}")
        
    except Exception as e:
        logger.error(f"[后台任务] 处理文件失败: {str(e)}", exc_info=True)
        # 更新状态为错误
        try:
            error_state = {
                "thread_id": thread_id,
                "resume_raw": "",
                "jd_content": jd_content,
                "status": "ERROR",
                "edit_summary": f"处理文件失败: {str(e)}"
            }
            redis_service.save_state(error_state)
        except:
            pass


@router.post("/optimize", response_model=ApiResponse)
async def upload_resume(
    resume_file: UploadFile = File(...),
    jd_content: str = Form(...),
    user_id: Optional[str] = Form(None)
):
    """
    上传简历和JD，初始化优化任务
    
    优化：立即返回，文件解析和工作流在后台异步执行
    """
    start_time = time.time()
    thread_id = None
    
    try:
        # 1. 读取文件（必须等待，但通常很快）
        file_content = await resume_file.read()
        file_size = len(file_content)
        
        # 2. 验证文件大小（快速验证）
        if file_size > settings.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"文件大小超过限制 ({settings.MAX_FILE_SIZE / 1024 / 1024}MB)"
            )
        
        # 3. 验证文件类型（快速验证）
        try:
            file_type = FileParser.get_file_type(resume_file.filename)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的文件格式: {str(e)}"
            )
        
        # 4. 生成thread_id（快速）
        thread_id = f"task_{uuid.uuid4().hex[:12]}"
        
        # 5. 创建待处理状态并保存到Redis（快速）
        pending_state = {
            "thread_id": thread_id,
            "resume_raw": "",  # 文件解析中，暂时为空
            "jd_content": jd_content,
            "radar_data": {},
            "total_score": 0,
            "critical_gaps": [],
            "user_answers": [],
            "current_question": None,
            "interview_history": [],
            "job_category": None,
            "iteration_count": 0,
            "status": "PENDING",  # 待处理状态
            "optimized_content": None,
            "edit_summary": None
        }
        try:
            redis_service.save_state(pending_state)
            logger.info(f"[API] 待处理状态已保存: {thread_id}")
        except Exception as e:
            logger.error(f"[API] 保存待处理状态失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"保存状态失败: {str(e)}"
            )
        
        # 6. 启动后台任务（不阻塞API返回）
        asyncio.create_task(process_file_background(
            thread_id=thread_id,
            file_content=file_content,
            filename=resume_file.filename,
            jd_content=jd_content
        ))
        
        total_time = time.time() - start_time
        logger.info(f"[API] /optimize 接口完成: thread_id={thread_id}, 总耗时={total_time:.2f}秒（已启动后台任务）")
        
        return ApiResponse(
            code=200,
            data=InitResponse(thread_id=thread_id, status="PENDING").dict(),
            message="文件上传成功，正在处理中..."
        )
        
    except HTTPException:
        raise
    except Exception as e:
        total_time = time.time() - start_time
        logger.error(f"[API] /optimize 接口失败: thread_id={thread_id}, 错误={str(e)}, 耗时={total_time:.2f}秒", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"上传失败: {str(e)}"
        )


@router.get("/status/{thread_id}", response_model=ApiResponse)
async def get_status(thread_id: str):
    """
    查询任务状态
    """
    try:
        state = redis_service.get_state(thread_id)
        if not state:
            raise StateNotFoundError(thread_id)
        
        # 构建响应
        current_status = state.get("status", "PENDING")
        if current_status == "PENDING":
            next_action = "PROCESSING"
        elif current_status == "INTERVIEWING":
            next_action = "NEED_INFO"
        elif current_status == "ERROR":
            next_action = "ERROR"
        else:
            next_action = "COMPLETED"
        
        response_data = {
            "status": current_status,
            "next_action": next_action
        }
        
        # 如果有雷达图数据
        if state.get("radar_data"):
            response_data["radar_data"] = RadarData(**state["radar_data"]).dict()
        
        # 如果有评分详情
        if state.get("total_score") is not None:
            suggestion = ""
            if state.get("critical_gaps"):
                suggestion = "您的简历还有优化空间，补充详细信息可提升匹配度。"
            response_data["score_details"] = ScoreDetails(
                current_total=state["total_score"],
                suggestion=suggestion
            ).dict()
        
        # 如果有采访问题
        if state.get("current_question"):
            response_data["interview"] = InterviewInfo(
                question=state["current_question"]
            ).dict()
        
        # 如果已完成
        if current_status == "COMPLETED":
            response_data["optimized_content"] = state.get("optimized_content", "")
            response_data["edit_summary"] = state.get("edit_summary", "")
        
        # 返回原始简历内容（用于前端显示）
        if state.get("resume_raw"):
            response_data["resume_raw"] = state["resume_raw"]
        
        # 返回用户画像（如果存在）
        if state.get("user_profile"):
            response_data["user_profile"] = state["user_profile"]
        
        # 如果有错误信息（ERROR状态时），返回给前端
        if state.get("error_info"):
            response_data["error_info"] = state["error_info"]
        
        return ApiResponse(
            code=200,
            data=response_data,
            message="success"
        )
        
    except StateNotFoundError:
        raise
    except Exception as e:
        logger.error(f"查询状态失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查询状态失败: {str(e)}"
        )


@router.post("/answer", response_model=ApiResponse)
async def submit_answer(request: dict = Body(...)):
    """
    提交补充回答
    """
    try:
        # 从请求体中获取数据
        thread_id = request.get("thread_id")
        answer = request.get("answer")
        
        if not thread_id or not answer:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="thread_id 和 answer 为必填项"
            )
        
        # 更新用户回答
        success = redis_service.update_user_answer(thread_id, answer)
        if not success:
            raise StateNotFoundError(thread_id)
        
        # 获取更新后的状态
        state = redis_service.get_state(thread_id)
        if not state:
            raise StateNotFoundError(thread_id)
        
        # 更新历史对话记录（将回答记录到最后一个问题）
        if state.get("interview_history"):
            # 找到最后一个未回答的问题
            for entry in reversed(state["interview_history"]):
                if not entry.get("answer"):
                    entry["answer"] = answer
                    logger.info(f"回答已记录到历史对话: iteration={entry.get('iteration', 0)}")
                    # 保存更新后的状态
                    redis_service.save_state(state)
                    break
        
        # 触发工作流继续执行（从诊断节点重新开始）
        from app.workflow.graph import run_workflow_async
        workflow_state = WorkflowState(**state)
        asyncio.create_task(run_workflow_async(workflow_state))
        
        logger.info(f"用户回答已提交: {thread_id}")
        
        return ApiResponse(
            code=200,
            message="信息提交成功，正在重新评估并生成最终方案。"
        )
        
    except StateNotFoundError:
        raise
    except Exception as e:
        logger.error(f"提交回答失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"提交回答失败: {str(e)}"
        )


@router.post("/confirm-profile", response_model=ApiResponse)
async def confirm_profile(request: dict = Body(...)):
    """
    确认用户画像
    """
    try:
        # 从请求体中获取数据
        thread_id = request.get("thread_id")
        user_profile = request.get("user_profile")
        
        if not thread_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="thread_id 为必填项"
            )
        
        if not user_profile:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="user_profile 为必填项"
            )
        
        # 获取当前状态
        state = redis_service.get_state(thread_id)
        if not state:
            raise StateNotFoundError(thread_id)
        
        # 验证user_profile格式
        required_fields = ["experience_level", "resume_quality", "data_richness", "project_experience"]
        for field in required_fields:
            if field not in user_profile:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"user_profile 缺少必填字段: {field}"
                )
        
        # 更新用户画像
        state["user_profile"] = user_profile
        state["user_profile_confirmed"] = True
        
        # 保存更新后的状态
        redis_service.save_state(state)
        
        # 继续执行工作流（从profile_confirmation节点继续，因为已确认，会直接进入router_node）
        # 注意：由于LangGraph的限制，我们需要手动执行后续节点
        workflow_state = WorkflowState(**state)
        
        # 执行路由节点，决定下一步
        next_node = router_node(workflow_state)
        
        # 根据路由结果执行相应节点
        if next_node == "interview":
            updated_state = interview_node(workflow_state)
            redis_service.save_state(updated_state)
        elif next_node == "polish":
            updated_state = polishing_node(workflow_state)
            redis_service.save_state(updated_state)
        
        logger.info(f"用户画像已确认，已执行路由节点，下一步: {next_node}")
        
        logger.info(f"用户画像已确认: {thread_id}")
        
        return ApiResponse(
            code=200,
            message="画像确认成功，正在继续处理...",
            data={
                "status": "DIAGNOSING",
                "next_action": "继续工作流"
            }
        )
        
    except StateNotFoundError:
        raise
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"确认画像失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"确认画像失败: {str(e)}"
        )


@router.get("/download/{thread_id}")
async def download_resume(thread_id: str, format: str = "pdf"):
    """
    下载优化后的简历
    """
    try:
        state = redis_service.get_state(thread_id)
        if not state:
            raise StateNotFoundError(thread_id)
        
        if state["status"] != "COMPLETED":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="简历尚未准备就绪"
            )
        
        optimized_content = state.get("optimized_content", "")
        if not optimized_content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="优化内容为空"
            )
        
        # 生成文件
        if format == "pdf":
            file_bytes = file_generator.generate_pdf(optimized_content, "优化后的简历")
            media_type = "application/pdf"
            filename = f"优化后的简历_{thread_id}.pdf"
        elif format == "docx":
            file_bytes = file_generator.generate_docx(optimized_content, "优化后的简历")
            media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            filename = f"优化后的简历_{thread_id}.docx"
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不支持的格式，仅支持 pdf 或 docx"
            )
        
        # 对文件名进行URL编码，支持中文字符
        encoded_filename = quote(filename, safe='')
        
        return StreamingResponse(
            file_bytes,
            media_type=media_type,
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"
            }
        )
            
    except StateNotFoundError:
        raise
    except Exception as e:
        logger.error(f"下载失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"下载失败: {str(e)}"
        )
