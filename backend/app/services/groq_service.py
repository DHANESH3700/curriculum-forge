import json
import re
import time
from flask import current_app
from groq import APIConnectionError, APIStatusError, APITimeoutError, Groq, RateLimitError


class GroqServiceError(Exception):
    """Domain exception raised when Groq API calls fail or are unconfigured."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class GroqService:
    """Dedicated wrapper around Groq Cloud API with retries, templates, and JSON parsing."""

    def _get_client(self) -> Groq:
        api_key = (current_app.config.get("GROQ_API_KEY") or "").strip()
        if not api_key or api_key == "your_groq_api_key_here":
            raise GroqServiceError(
                "GROQ_API_KEY is not configured on the backend server. Please set GROQ_API_KEY in backend/.env.",
                status_code=503,
            )
        timeout = current_app.config.get("GROQ_TIMEOUT_SECONDS", 60)
        return Groq(api_key=api_key, timeout=timeout)

    @staticmethod
    def _extract_json(raw_text: str) -> dict:
        """Parse JSON even if wrapped in markdown code fences."""
        text = (raw_text or "").strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text)
            text = re.sub(r"\s*```$", "", text)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                return json.loads(match.group(0))
            raise GroqServiceError(
                "Groq returned a non-JSON response. Please try generating again.",
                status_code=502,
            )

    def _call_chat(
        self,
        messages: list[dict],
        model: str | None = None,
        json_mode: bool = False,
        max_tokens: int | None = None,
        temperature: float | None = None,
        max_retries: int = 2,
    ) -> str:
        client = self._get_client()
        chosen_model = model or current_app.config.get(
            "GROQ_PRIMARY_MODEL", "openai/gpt-oss-120b"
        )
        chosen_max_tokens = max_tokens or current_app.config.get("GROQ_MAX_TOKENS", 8192)
        chosen_temp = (
            temperature
            if temperature is not None
            else current_app.config.get("GROQ_TEMPERATURE", 0.4)
        )

        kwargs = {
            "model": chosen_model,
            "messages": messages,
            "max_tokens": chosen_max_tokens,
            "temperature": chosen_temp,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        last_err = None
        for attempt in range(max_retries + 1):
            try:
                response = client.chat.completions.create(**kwargs)
                content = response.choices[0].message.content
                return content or ""
            except (RateLimitError, APITimeoutError, APIConnectionError) as exc:
                last_err = exc
                if attempt < max_retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                raise GroqServiceError(
                    "Groq API is temporarily unavailable or rate-limited. Please retry shortly.",
                    status_code=503,
                ) from exc
            except APIStatusError as exc:
                if exc.status_code == 401:
                    raise GroqServiceError(
                        "Invalid GROQ_API_KEY configured on the server.",
                        status_code=503,
                    ) from exc
                raise GroqServiceError(
                    f"Groq API error (HTTP {exc.status_code}). Please check model configuration or prompt size.",
                    status_code=502,
                ) from exc
            except Exception as exc:
                last_err = exc
                break

        raise GroqServiceError(
            f"Unexpected AI service error: {last_err}", status_code=502
        )

    def generate_curriculum(self, req: dict, rag_context: str = "") -> dict:
        """Generate a complete structured curriculum JSON using the primary Groq model."""
        rag_block = (
            f"\n\nRETRIEVED KNOWLEDGE BASE REFERENCES (use to ground terminology & standards):\n{rag_context[:6000]}"
            if rag_context
            else "\n\nNo external knowledge base documents provided; rely on standard academic best practices."
        )

        system_prompt = (
            "You are CurricuForge, a Senior Academic Curriculum Architect. "
            "Respond ONLY with a valid JSON object matching the exact schema requested. "
            "Tailor every module, topic, lab, learning outcome, assessment, and industry skill specifically "
            "to the user's course parameters. Never return placeholder or generic lorem text."
        )

        user_prompt = f"""Design a comprehensive, industry-aligned academic curriculum with these exact specifications:
- Course Name: {req['course_name']}
- Academic Discipline: {req['academic_discipline']}
- Educational Level: {req['educational_level']}
- Degree / Program: {req['degree_program']}
- Semester Duration: {req['semester_duration_weeks']} weeks
- Number of Semesters: {req['num_semesters']}
- Weekly Teaching Hours: {req['weekly_teaching_hours']}
- Semester Start Date: {req['semester_start_date']}
- Total Credits: {req['total_credits']}
- Student Prerequisites: {req['prerequisites'] or 'None specified'}
- Course Difficulty: {req['difficulty']}
- Target Audience: {req['target_audience'] or 'General learners'}
- Industry Domain: {req['industry_domain'] or req['academic_discipline']}
- Required Technical Skills: {req['required_technical_skills'] or 'Core domain skills'}
- Preferred Learning Methodology: {req['learning_methodology']}
- Additional Instructions: {req['additional_instructions'] or 'None'}
{rag_block}

Return ONLY a JSON object with this structure:
{{
  "course_overview": "Detailed 2-3 sentence academic course description.",
  "course_objectives": ["Objective 1", "Objective 2", "Objective 3", "Objective 4"],
  "evaluation_strategy": "Balanced breakdown of formative, summative, lab, and capstone grading.",
  "project_recommendations": ["Mini-project or capstone idea 1", "Idea 2", "Idea 3"],
  "semesters": [
    {{
      "semester_number": 1,
      "title": "Semester Theme Title",
      "summary": "Brief focus of this semester.",
      "total_hours": 48,
      "modules": [
        {{
          "title": "Module Title",
          "description": "What this module covers.",
          "suggested_hours": 16,
          "topics": [
            {{
              "unit_name": "Unit 1.1",
              "title": "Topic Title",
              "subtopics": ["Subtopic A", "Subtopic B", "Subtopic C"],
              "teaching_hours": 4,
              "practical_activities": ["Hands-on lab or exercise"],
              "learning_resources": ["Textbook / Documentation / Paper"]
            }}
          ]
        }}
      ]
    }}
  ],
  "learning_outcomes": [
    {{
      "code": "CLO-1",
      "outcome_type": "CLO",
      "bloom_level": "Apply",
      "category": "Skill-based",
      "statement": "Measurable outcome starting with an action verb."
    }},
    {{
      "code": "PLO-1",
      "outcome_type": "PLO",
      "bloom_level": "Create",
      "category": "Application-based",
      "statement": "Program-level measurable outcome."
    }}
  ],
  "assessments": [
    {{
      "assessment_type": "Multiple-Choice Question",
      "difficulty": "{req['difficulty']}",
      "title": "Short Assessment Title",
      "prompt": "Question or task prompt",
      "options": ["A) ...", "B) ...", "C) ...", "D) ..."],
      "answer_key": "Correct option or concise grading key",
      "rubric": "Criteria and weight distribution"
    }}
  ],
  "industry_alignment": {{
    "technical_skills": ["Skill 1", "Skill 2"],
    "emerging_technologies": ["Tech 1", "Tech 2"],
    "industry_applications": ["Application 1", "Application 2"],
    "recommended_tools": ["Tool 1", "Tool 2"],
    "career_opportunities": ["Role 1", "Role 2"],
    "skill_gap_analysis": "Concise analysis of common academic vs industry gaps.",
    "suggested_improvements": ["Improvement 1", "Improvement 2"]
  }}
}}

Ensure semesters length matches {req['num_semesters']}, each semester has at least 2 modules, each module has at least 2 topics, learning_outcomes includes at least 4 CLOs and 2 PLOs across Bloom's levels, and assessments includes MCQs, short/long answers, lab exercises, and a capstone/mini-project. The backend will create the dated timetable from the academic calendar; do not invent session dates. Set each semester's total_hours to {req['semester_duration_weeks']} × {req['weekly_teaching_hours']} = {req['semester_duration_weeks'] * req['weekly_teaching_hours']} hours."""

        raw = self._call_chat(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            model=current_app.config.get("GROQ_PRIMARY_MODEL"),
            json_mode=True,
        )
        return self._extract_json(raw)

    def generate_outcomes(self, curriculum: dict, focus: str = "") -> list[dict]:
        """Generate measurable CLOs & PLOs classified with Bloom's Taxonomy."""
        prompt = f"""Generate 6 measurable Course Learning Outcomes (CLOs) and 3 Program Learning Outcomes (PLOs) for:
Course: {curriculum['title']} ({curriculum['discipline']}, {curriculum['educational_level']})
Description: {curriculum.get('description', '')}
Focus area: {focus or 'Comprehensive knowledge, skill, and application outcomes'}

Use Bloom's Taxonomy levels (Remember, Understand, Apply, Analyze, Evaluate, Create) and categories (Knowledge-based, Skill-based, Application-based).
Return ONLY JSON:
{{
  "learning_outcomes": [
    {{
      "code": "CLO-1",
      "outcome_type": "CLO",
      "bloom_level": "Analyze",
      "category": "Knowledge-based",
      "statement": "Analyze..."
    }}
  ]
}}"""
        raw = self._call_chat(
            messages=[
                {
                    "role": "system",
                    "content": "You are an academic accreditation and Outcomes-Based Education specialist. Output valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            model=current_app.config.get("GROQ_PRIMARY_MODEL"),
            json_mode=True,
            max_tokens=2500,
        )
        data = self._extract_json(raw)
        return data.get("learning_outcomes", [])

    def generate_assessments(
        self, curriculum: dict, difficulty: str, assessment_type: str
    ) -> list[dict]:
        """Generate structured assessments and rubrics for a curriculum."""
        prompt = f"""Create 6 high-quality assessments for:
Course: {curriculum['title']} ({curriculum['discipline']}, {curriculum['educational_level']})
Difficulty: {difficulty}
Requested Assessment Type: {assessment_type}
Course Overview: {curriculum.get('description', '')}

Include a rich mix matching the requested type (MCQs with 4 options, short-answer, long-answer, practical assignment, lab exercise, mini-project/capstone) with clear grading rubrics.
Return ONLY JSON:
{{
  "assessments": [
    {{
      "assessment_type": "Laboratory Exercise",
      "difficulty": "{difficulty}",
      "title": "Title",
      "prompt": "Detailed prompt",
      "options": [],
      "answer_key": "Expected solution summary",
      "rubric": "40% Design, 40% Implementation, 20% Analysis"
    }}
  ]
}}"""
        raw = self._call_chat(
            messages=[
                {
                    "role": "system",
                    "content": "You are a university assessment designer. Output valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            model=current_app.config.get("GROQ_PRIMARY_MODEL"),
            json_mode=True,
            max_tokens=3500,
        )
        data = self._extract_json(raw)
        return data.get("assessments", [])

    def generate_question_bank(
        self, curriculum: dict, semester: dict, options: dict | None = None
    ) -> dict:
        """Generate a chapter-balanced semester exam and practical question bank."""
        options = options or {}
        chapters = []
        for module in semester.get("modules", []):
            topics = [
                topic.get("title", "")
                for topic in module.get("topics", [])
                if topic.get("title")
            ]
            chapters.append({
                "name": module.get("title", "Chapter"),
                "topics": topics,
                "description": module.get("description", ""),
            })
        if not chapters:
            raise GroqServiceError(
                "This semester has no chapters/modules to create a question bank from.",
                status_code=400,
            )

        exam_chapters = [chapter["name"] for chapter in chapters]
        chapter_weights = options.get("chapter_weights", {})
        difficulty_balance = options.get("difficulty_balance", "balanced")
        bloom_focus = options.get("bloom_focus", "balanced")
        pattern = {
            "total_marks": 70,
            "short_question_count": 10,
            "short_marks_each": 2,
            "short_section_marks": 20,
            "long_bank_count": 20,
            "long_question_marks": 10,
            "long_attempt_count": 5,
            "long_section_marks": 50,
            "practical_question_count": 10,
            "practical_marks_each": 10,
            "chapters": exam_chapters,
            "chapter_weights": {
                name: max(1, min(5, int(chapter_weights.get(name, 1))))
                for name in exam_chapters
            },
            "difficulty_balance": difficulty_balance,
            "bloom_focus": bloom_focus,
        }

        def assigned_chapters(count: int) -> list[str]:
            weighted_chapters = []
            for name in exam_chapters:
                weight = pattern["chapter_weights"][name]
                weighted_chapters.extend([name] * weight)
            assignments = exam_chapters[: min(count, len(exam_chapters))]
            while len(assignments) < count:
                assignments.append(
                    weighted_chapters[
                        (len(assignments) - min(count, len(exam_chapters)))
                        % len(weighted_chapters)
                    ]
                )
            return assignments

        chapter_context = json.dumps(chapters, ensure_ascii=False)

        def generate_set(
            label: str,
            count: int,
            marks: int,
            guidance: str,
            max_tokens: int,
        ) -> list[dict]:
            assignments = assigned_chapters(count)
            prompt = f"""Create exactly {count} original {label} questions for this semester exam.
Course: {curriculum.get('title', '')}
Discipline: {curriculum.get('discipline', '')}
Semester: {semester.get('semester_number', '')} - {semester.get('title', '')}
Each question is worth exactly {marks} marks.
Curriculum chapters and their taught content: {chapter_context}
Chapter emphasis weights (1 = standard, 5 = highest emphasis): {json.dumps(pattern["chapter_weights"])}
Difficulty balance: {difficulty_balance}. If balanced, vary questions between Intermediate and Advanced.
Bloom level focus: {bloom_focus}. If balanced, vary levels across Remember, Understand, Apply, Analyze, Evaluate, and Create.
Assign question 1 to chapter "{assignments[0]}" and continue using this repeating chapter order:
{json.dumps(assignments, ensure_ascii=False)}
Write questions strictly from the specified course and chapter content. Avoid duplicates.
{guidance}
Return ONLY JSON in this exact shape:
{{"questions":[{{"question":"Question text","answer_outline":"Concise instructor-only key points or expected practical evidence","difficulty":"Intermediate","bloom_level":"Apply","practical_type":"Optional type for practical questions"}}]}}
The questions array must contain exactly {count} objects."""
            raw = self._call_chat(
                messages=[
                    {
                        "role": "system",
                        "content": "You are an experienced university semester-exam question setter. Produce clear, fair, syllabus-aligned questions in valid JSON only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                model=current_app.config.get("GROQ_PRIMARY_MODEL"),
                json_mode=True,
                max_tokens=max_tokens,
                temperature=0.35,
            )
            generated = self._extract_json(raw).get("questions")
            if not isinstance(generated, list) or len(generated) != count:
                raise GroqServiceError(
                    f"AI returned an incomplete {label} set; expected exactly {count} questions. Please retry.",
                    status_code=502,
                )
            normalized = []
            for index, item in enumerate(generated):
                question = item.get("question", "") if isinstance(item, dict) else str(item)
                if not str(question).strip():
                    raise GroqServiceError(
                        f"AI returned an empty {label} question. Please retry.",
                        status_code=502,
                    )
                answer_outline = (
                    str(item.get("answer_outline", "")).strip()
                    if isinstance(item, dict)
                    else ""
                )
                if not answer_outline:
                    raise GroqServiceError(
                        f"AI omitted the instructor answer outline for a {label} question. Please retry.",
                        status_code=502,
                    )
                difficulty = (
                    str(item.get("difficulty", "Intermediate")).title()
                    if isinstance(item, dict)
                    else "Intermediate"
                )
                if difficulty not in {"Beginner", "Intermediate", "Advanced"}:
                    raise GroqServiceError(
                        f"AI returned an invalid difficulty for a {label} question.",
                        status_code=502,
                    )
                bloom_level = (
                    str(item.get("bloom_level", "Apply")).title()
                    if isinstance(item, dict)
                    else "Apply"
                )
                if bloom_level not in {
                    "Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"
                }:
                    raise GroqServiceError(
                        f"AI returned an invalid Bloom level for a {label} question.",
                        status_code=502,
                    )
                normalized_item = {
                    "number": index + 1,
                    "chapter": assignments[index],
                    "question": str(question).strip(),
                    "marks": marks,
                    "answer_outline": answer_outline,
                    "difficulty": difficulty,
                    "bloom_level": bloom_level,
                    "approved": False,
                }
                if label == "practical":
                    normalized_item["practical_type"] = (
                        str(item.get("practical_type") or "Practical application")
                        if isinstance(item, dict)
                        else "Practical application"
                    )
                normalized.append(normalized_item)
            return normalized

        short_questions = generate_set(
            "short-answer",
            20,
            2,
            "Each should be answerable briefly in a few sentences and suitable for a 2-mark university exam question.",
            3000,
        )
        long_questions = generate_set(
            "long-answer",
            20,
            10,
            "Each should demand a developed explanation, derivation, comparison, analysis, or design appropriate for a 10-mark answer. Make every question distinct.",
            4500,
        )
        practical_questions = generate_set(
            "practical",
            10,
            10,
            "Every question must require a concrete practical task such as implementing, configuring, solving, measuring, drawing, or interpreting a result. State expected deliverable or evidence.",
            3000,
        )
        return {
            "pattern": pattern,
            "short_questions": short_questions,
            "long_questions": long_questions,
            "practical_questions": practical_questions,
        }

    def regenerate_question(
        self, curriculum: dict, semester: dict, question: dict, section: str
    ) -> dict:
        """Regenerate one syllabus-aligned question while preserving its type and marks."""
        prompt = f"""Create one replacement {section} question for:
Course: {curriculum.get('title', '')} ({curriculum.get('discipline', '')})
Semester: {semester.get('semester_number', '')} - {semester.get('title', '')}
Chapter: {question.get('chapter', '')}
Marks: {question.get('marks', '')}
Difficulty: {question.get('difficulty', 'Intermediate')}
Bloom level: {question.get('bloom_level', 'Apply')}
Existing question to replace (do not repeat): {question.get('question', '')}
Use only topics taught in this chapter:
{json.dumps(semester.get('modules', []), ensure_ascii=False)[:5000]}
Return one distinct question and concise instructor-only answer outline. For practical questions, include a practical_type.
Return ONLY JSON:
{{"question":"...","answer_outline":"...","difficulty":"Intermediate","bloom_level":"Apply","practical_type":"..."}}
"""
        raw = self._call_chat(
            messages=[
                {
                    "role": "system",
                    "content": "You are a university question setter. Produce one valid JSON question grounded in the supplied syllabus.",
                },
                {"role": "user", "content": prompt},
            ],
            model=current_app.config.get("GROQ_PRIMARY_MODEL"),
            json_mode=True,
            max_tokens=1200,
            temperature=0.35,
        )
        result = self._extract_json(raw)
        if not result.get("question") or not result.get("answer_outline"):
            raise GroqServiceError(
                "AI returned an incomplete replacement question. Please retry.",
                status_code=502,
            )
        return {
            **question,
            "question": str(result["question"]).strip(),
            "answer_outline": str(result["answer_outline"]).strip(),
            "difficulty": str(result.get("difficulty", question.get("difficulty", "Intermediate"))).title(),
            "bloom_level": str(result.get("bloom_level", question.get("bloom_level", "Apply"))).title(),
            "practical_type": str(result.get("practical_type", question.get("practical_type", ""))),
            "approved": False,
        }

    def generate_industry_alignment(
        self, curriculum: dict, target_industry: str = ""
    ) -> dict:
        """Generate industry alignment, emerging technologies, and skill gap analysis."""
        prompt = f"""Perform an industry alignment and skill-gap analysis for:
Course: {curriculum['title']} ({curriculum['discipline']}, {curriculum['educational_level']})
Target Industry: {target_industry or curriculum.get('industry_domain') or curriculum['discipline']}
Current Description: {curriculum.get('description', '')}

Return ONLY JSON:
{{
  "industry_alignment": {{
    "technical_skills": ["..."],
    "emerging_technologies": ["..."],
    "industry_applications": ["..."],
    "recommended_tools": ["..."],
    "career_opportunities": ["..."],
    "skill_gap_analysis": "...",
    "suggested_improvements": ["..."]
  }}
}}"""
        raw = self._call_chat(
            messages=[
                {
                    "role": "system",
                    "content": "You are an academic-industry curriculum advisor. Output valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            model=current_app.config.get("GROQ_PRIMARY_MODEL"),
            json_mode=True,
            max_tokens=2500,
        )
        data = self._extract_json(raw)
        return data.get("industry_alignment", {})

    def chat_with_assistant(
        self,
        history: list[dict],
        user_message: str,
        primary_context: str = "",
        compare_context: str = "",
    ) -> str:
        """Converse with the AI Curriculum Assistant using context and conversation history."""
        system_parts = [
            "You are CurricuForge AI Assistant, an expert academic curriculum consultant.",
            "Help educators improve syllabi, add practical labs, align with industry, reduce workload, design projects, explain Bloom's outcomes, and compare curriculum versions.",
            "Distinguish clearly between AI-generated suggestions and verified institutional standards.",
        ]
        if primary_context:
            system_parts.append(f"\nPRIMARY CURRICULUM CONTEXT:\n{primary_context[:4500]}")
        if compare_context:
            system_parts.append(f"\nCOMPARISON CURRICULUM CONTEXT:\n{compare_context[:3500]}")

        messages = [{"role": "system", "content": "\n".join(system_parts)}]
        # Keep the most recent 12 turns to stay safely within token budgets
        for msg in history[-12:]:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": user_message})

        return self._call_chat(
            messages=messages,
            model=current_app.config.get("GROQ_PRIMARY_MODEL"),
            json_mode=False,
            max_tokens=2048,
            temperature=0.5,
        )

    def summarize_session_title(self, first_message: str) -> str:
        """Use the faster Groq model for lightweight session title generation."""
        try:
            raw = self._call_chat(
                messages=[
                    {
                        "role": "system",
                        "content": "Create a concise 3-6 word title for this curriculum chat prompt. Return only the title without quotes.",
                    },
                    {"role": "user", "content": first_message[:300]},
                ],
                model=current_app.config.get("GROQ_FAST_MODEL"),
                json_mode=False,
                max_tokens=30,
                temperature=0.2,
                max_retries=1,
            )
            title = raw.strip().strip('"').strip("'")
            return title[:60] if title else first_message[:50]
        except GroqServiceError:
            return first_message[:50]
