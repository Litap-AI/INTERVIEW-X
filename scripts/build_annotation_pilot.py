"""Build the blinded INTERVIEW-X human annotation pilot."""

import csv
import json
import random
from datetime import UTC, datetime
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from interview_x.schemas.records import (
    AnswerRecord,
    ProvenanceRecord,
    QuestionRecord,
)
from interview_x.taxonomy.loader import load_taxonomy_files
from interview_x.taxonomy.record_validator import validate_question_taxonomy

ROOT = Path(__file__).resolve().parents[1]
PILOT_ID = "INTERVIEW-X-HA-001"
OUTPUT = ROOT / "data" / "pilot" / PILOT_ID
DIMENSIONS = [
    "relevance",
    "domain_accuracy",
    "specificity",
    "contribution_clarity",
    "reasoning_quality",
    "evidence_quality",
    "outcome_and_impact",
    "reflection_and_learning",
    "communication_clarity",
    "ethical_judgment",
]

# Each row:
# job family, role, seniority, difficulty, industry, employment context,
# competencies, question, synthetic answer.

GROUPS = [
    {
        "name": "behavioural",
        "format": "behavioral_past",
        "intents": ["elicit_past_evidence"],
        "evidence": [
            "situation_context",
            "personal_contribution",
            "action_taken",
            "outcome",
            "reflection",
        ],
        "items": [
            (
                "software_engineering",
                "Software Engineer",
                "mid_level",
                "applied",
                "information_technology",
                "experienced_lateral_recruitment",
                ["conflict_management", "collaboration", "communication"],
                "Describe a time two developers disagreed about how to deliver a project under a tight deadline. What did you do?",
                "On a product release, two developers disagreed about whether to rewrite a reporting module or patch it. I asked each to explain the risks, then we reviewed the deadline and customer impact. I suggested fixing the two most serious defects and postponing the rewrite. We released on the planned date. I did not formally document why we chose that option, which caused a similar discussion a few weeks later.",
            ),
            (
                "finance_and_accounting",
                "Finance Associate",
                "early_career",
                "applied",
                "banking_financial_services_and_insurance",
                "campus_fresher_recruitment",
                ["analytical_reasoning", "accountability", "quality_orientation"],
                "Tell me about a time you noticed an inconsistency in a financial record. How did you investigate it?",
                "During a month-end exercise, the invoice total did not match the ledger. I checked the entries one by one and found that a credit note had been entered twice. I informed the senior accountant, corrected the working sheet after approval, and checked the related vendor entries. The difference was resolved before the internal review. I also made a note to check credit notes separately in future reconciliations.",
            ),
            (
                "human_resources",
                "HR Operations Executive",
                "early_career",
                "applied",
                "retail_and_ecommerce",
                "campus_fresher_recruitment",
                ["communication", "planning_and_organization", "collaboration"],
                "Describe a time you had to coordinate people with different priorities to complete an administrative task.",
                "I helped coordinate onboarding for a group of new store employees. The store manager wanted everyone on the floor quickly, while the HR team needed documents completed first. I shared a checklist and called the employees who had missing documents. Some people responded late, so I followed up with the manager and rearranged the induction slots. Most employees completed the process that week, although two joined the next scheduled session.",
            ),
            (
                "sales_and_customer_success",
                "Customer Success Associate",
                "mid_level",
                "complex",
                "information_technology",
                "experienced_lateral_recruitment",
                ["customer_orientation", "stakeholder_management", "communication"],
                "Tell me about a difficult customer interaction and how you worked towards resolving it.",
                "A customer was frustrated because a software migration had delayed access to a reporting feature. I listened to the issue, checked the support history, and found that our earlier update had not explained the workaround clearly. I arranged a call with the technical team and sent the customer a revised update. The customer continued using the product, but I cannot say that the interaction alone prevented the account from leaving.",
            ),
            (
                "healthcare_and_life_sciences",
                "Hospital Operations Coordinator",
                "mid_level",
                "complex",
                "healthcare",
                "experienced_lateral_recruitment",
                ["communication", "prioritization", "accountability"],
                "Describe a time an important handover was incomplete. How did you respond?",
                "During an evening shift, the incoming operations team did not receive a complete list of pending maintenance requests. I noticed that one service area had not been included. I checked the log with the outgoing coordinator, contacted the maintenance supervisor, and updated the handover sheet. The team acknowledged the pending work. After that, we started using a shared checklist, although I did not measure whether missed items reduced.",
            ),
            (
                "engineering_and_manufacturing",
                "Production Planner",
                "senior",
                "complex",
                "manufacturing",
                "experienced_lateral_recruitment",
                [
                    "planning_and_organization",
                    "stakeholder_management",
                    "decision_making",
                ],
                "Tell me about a time a supplier delay affected a production plan. What actions did you take?",
                "A supplier informed us that a component shipment would arrive later than planned. I checked which orders depended on that component, spoke with procurement and production, and moved available work to another line. I also asked the sales team to confirm which customer deliveries had the least flexibility. We avoided stopping the entire plant, but one order still shipped late. The next planning cycle included a more visible supplier-risk column.",
            ),
            (
                "data_and_ai",
                "Data Analyst",
                "mid_level",
                "applied",
                "information_technology",
                "experienced_lateral_recruitment",
                ["analytical_reasoning", "quality_orientation", "communication"],
                "Describe a time you found that a report or dashboard was misleading. How did you handle it?",
                "A sales dashboard showed a sudden improvement in conversion. Before sharing it, I compared the figures with the source table and noticed that a filter had excluded several unsuccessful transactions. I checked the query, corrected the filter, and told the manager that the earlier chart should not be used. The revised result showed a smaller change. I added a query review step, but the team did not formally adopt it as a standard.",
            ),
            (
                "education_and_research",
                "School Teacher",
                "early_career",
                "applied",
                "education_and_research",
                "career_transition",
                ["communication", "adaptability", "learning_agility"],
                "Tell me about a time you changed your approach because learners were not responding as expected.",
                "I was teaching a topic through slides, but several students were not participating. I tried a short group activity using examples from everyday life. More students contributed, although a few still preferred individual work. I asked for feedback after class and used a combination of explanation and activities in the next lesson.",
            ),
        ],
    },
    {
        "name": "situational",
        "format": "situational_hypothetical",
        "intents": ["assess_hypothetical_judgment", "assess_prioritization"],
        "evidence": [
            "reasoning",
            "constraints_and_tradeoffs",
            "stakeholders",
            "action_taken",
        ],
        "items": [
            (
                "software_engineering",
                "Senior Software Engineer",
                "senior",
                "complex",
                "information_technology",
                "experienced_lateral_recruitment",
                ["decision_making", "risk_awareness", "technical_knowledge"],
                "A production release is due today, but the final test reveals a defect affecting a small number of users. What would you do?",
                "I would first establish the severity, affected users, and whether the defect could cause data loss or a security issue. I would inform the release owner and relevant stakeholders, then compare a rollback, a targeted fix, and delaying the release. I would not approve the release solely because the deadline is close. The decision would depend on the evidence, available mitigation, and the authorised release process.",
            ),
            (
                "finance_and_accounting",
                "Finance Associate",
                "early_career",
                "applied",
                "banking_financial_services_and_insurance",
                "campus_fresher_recruitment",
                ["ethical_judgment", "professional_responsibility", "risk_awareness"],
                "You notice that a colleague has divided a vendor payment into smaller entries that appear to avoid an approval threshold. How would you respond?",
                "I would avoid assuming intent from the entries alone. I would check the applicable transaction records and approval policy, preserve the relevant documentation, and raise the concern through the designated finance or compliance channel. I would not alter the entries myself or confront the person in a way that could compromise the review. I would follow the organisation's escalation and confidentiality procedures.",
            ),
            (
                "human_resources",
                "HR Manager",
                "manager",
                "complex",
                "general_cross_functional",
                "experienced_lateral_recruitment",
                ["ethical_judgment", "professional_responsibility", "communication"],
                "A senior manager asks you to share a candidate's personal information with colleagues who are not involved in recruitment. What would you do?",
                "I would ask what business purpose requires the information and check our access and privacy rules. I would share only information authorised for that purpose, and only with people who need it. If the request remained outside the permitted process, I would explain the concern and consult the appropriate privacy or HR authority. I would record the decision according to policy.",
            ),
            (
                "healthcare_and_life_sciences",
                "Hospital Operations Coordinator",
                "mid_level",
                "complex",
                "healthcare",
                "experienced_lateral_recruitment",
                ["prioritization", "communication", "risk_awareness"],
                "Two service areas report urgent operational problems at the same time, and only one support team is available. How would you decide what to handle first?",
                "I would gather enough information to understand immediate safety, service continuity, and the consequences of delay in both areas. I would involve the responsible clinical or operational leads rather than make clinical judgments outside my role. I would allocate support according to the authorised escalation process, communicate the expected response to both areas, and seek additional resources if neither issue could safely wait.",
            ),
            (
                "engineering_and_manufacturing",
                "Quality Supervisor",
                "senior",
                "complex",
                "manufacturing",
                "experienced_lateral_recruitment",
                ["quality_orientation", "risk_awareness", "decision_making"],
                "A production line is meeting its output target, but a sample inspection suggests a recurring defect. The shift manager wants production to continue. What would you do?",
                "I would check the inspection evidence and determine the potential impact using the plant's quality procedure. I would inform the authorised quality and production leads and follow the defined hold, containment, or escalation process. I would not ignore a safety or compliance risk to protect an output target. If production could continue safely with a controlled boundary, that decision should be documented by the authorised owner.",
            ),
            (
                "sales_and_customer_success",
                "Customer Support Lead",
                "lead",
                "complex",
                "information_technology",
                "experienced_lateral_recruitment",
                ["customer_orientation", "communication", "decision_making"],
                "A major customer reports an outage while several smaller customers are also waiting for support. How would you manage the response?",
                "I would use the incident severity and business-impact rules rather than the customer's size alone. I would confirm whether there is a shared incident, assign clear ownership, and ensure all affected customers receive accurate updates. If the major customer has a dedicated escalation route, I would use it without leaving other customers without acknowledgement. I would review the queue and request additional help if the response capacity is insufficient.",
            ),
            (
                "public_sector_and_policy",
                "Public Service Officer",
                "manager",
                "complex",
                "public_administration",
                "government_recruitment",
                [
                    "ethical_judgment",
                    "professional_responsibility",
                    "procedural_fairness",
                ],
                "An influential person asks you to move an application ahead of others, although it does not meet the published priority rules. How would you respond?",
                "I would check the published eligibility and priority criteria and apply them consistently. I would explain that the application can receive only the treatment allowed by the rules. If the person raises a genuine urgent circumstance, I would direct them to the formal exception or grievance process rather than create an informal preference. I would document any instruction that appears to conflict with procedure and seek guidance from the designated authority.",
            ),
            (
                "business_and_operations",
                "Fleet Coordinator",
                "mid_level",
                "applied",
                "logistics_and_transport",
                "experienced_lateral_recruitment",
                ["prioritization", "problem_solving", "stakeholder_management"],
                "Severe weather disrupts several delivery routes. Some shipments are urgent, but drivers are concerned about road conditions. How would you respond?",
                "I would first obtain reliable route and weather information and follow the company's safety rules. I would not pressure drivers to use unsafe routes to meet delivery targets. I would identify shipments that can be rescheduled, contact customers about revised estimates, and coordinate alternative routes only where they are approved and safe. I would record the decisions and escalate any shipment with special handling requirements.",
            ),
        ],
    },
    {
        "name": "technical_domain",
        "format": "knowledge_explanation",
        "intents": ["assess_domain_knowledge", "assess_problem_solving"],
        "evidence": [
            "reasoning",
            "action_taken",
            "outcome",
        ],
        "items": [
            (
                "software_engineering",
                "Backend Developer",
                "mid_level",
                "applied",
                "information_technology",
                "experienced_lateral_recruitment",
                ["technical_knowledge", "problem_solving"],
                "Explain idempotency in an API and describe a situation where it matters.",
                "An operation is idempotent when repeating the same request produces the same intended state as performing it once. For example, setting an account preference to a specified value can be idempotent, while charging a card again may not be. For payment requests, a service can use an idempotency key and store the result associated with that key so retries do not create duplicate charges. The storage and expiry rules also need to be designed carefully.",
            ),
            (
                "data_and_ai",
                "Data Analyst",
                "early_career",
                "applied",
                "information_technology",
                "campus_fresher_recruitment",
                ["analytical_reasoning", "technical_knowledge", "communication"],
                "In a business report, what is the difference between a missing value and a value of zero? Why does it matter?",
                "Zero is an observed or recorded quantity that means none, while a missing value means the value is not available or was not recorded. They should not be treated as interchangeable. For example, zero sales and an unknown sales figure have different meanings. Replacing missing values with zero without understanding why they are missing can distort averages and totals.",
            ),
            (
                "finance_and_accounting",
                "Accounts Executive",
                "early_career",
                "foundational",
                "banking_financial_services_and_insurance",
                "campus_fresher_recruitment",
                ["functional_expertise", "analytical_reasoning"],
                "What is a bank reconciliation, and what types of differences might it identify?",
                "A bank reconciliation compares the cash balance in the organisation's books with the balance shown by the bank. Differences can arise from timing, such as deposits in transit or cheques not yet presented, as well as bank charges, interest, recording errors, or transactions not yet entered in the books. The purpose is to explain the difference and make supported adjustments where needed.",
            ),
            (
                "human_resources",
                "Talent Acquisition Specialist",
                "mid_level",
                "applied",
                "general_cross_functional",
                "experienced_lateral_recruitment",
                ["functional_expertise", "ethical_judgment", "communication"],
                "What makes an interview structured, and why might an organisation use a structured format?",
                "A structured interview uses job-related questions and consistent assessment criteria across candidates. Interviewers receive guidance on asking questions and evaluating responses. It can improve comparability and reduce reliance on informal impressions. The questions and scoring criteria still need to be based on the job, and the process should be reviewed for accessibility and unintended bias.",
            ),
            (
                "engineering_and_manufacturing",
                "Maintenance Technician",
                "mid_level",
                "applied",
                "automotive",
                "iti_and_vocational_recruitment",
                ["technical_knowledge", "problem_solving", "risk_awareness"],
                "Explain the difference between preventive and predictive maintenance, with an example of each.",
                "Preventive maintenance is performed at planned intervals or after a defined amount of use, such as replacing a filter every specified number of operating hours. Predictive maintenance uses condition information, such as vibration or temperature trends, to estimate when maintenance may be needed. Predictive maintenance depends on reliable measurements and suitable interpretation; it is not simply replacing scheduled checks with a sensor.",
            ),
            (
                "healthcare_and_life_sciences",
                "Health Records Coordinator",
                "mid_level",
                "applied",
                "healthcare",
                "experienced_lateral_recruitment",
                [
                    "quality_orientation",
                    "professional_responsibility",
                    "technical_knowledge",
                ],
                "Why is it important to maintain an audit trail when correcting an electronic health record?",
                "An audit trail helps show what was changed, when it was changed, and which authorised user made the change. Corrections should follow the organisation's approved process and preserve the original information where required. This supports traceability, accountability, and review. Access controls and privacy rules are also important because the record contains sensitive information.",
            ),
            (
                "software_engineering",
                "Cybersecurity Analyst",
                "mid_level",
                "complex",
                "information_technology",
                "experienced_lateral_recruitment",
                ["technical_knowledge", "risk_awareness", "systems_thinking"],
                "Explain role-based access control and one limitation that a system designer should consider.",
                "Role-based access control assigns permissions to roles, and users receive permissions through their assigned roles. It can simplify administration when job responsibilities are stable. A limitation is that roles can become too broad or accumulate over time, creating excessive access. A design should include role review, least privilege, separation of duties where needed, and a process for temporary or exceptional access.",
            ),
            (
                "engineering_and_manufacturing",
                "Agricultural Systems Technician",
                "mid_level",
                "applied",
                "agriculture_and_allied",
                "skilled_trade_assessment",
                ["technical_knowledge", "analytical_reasoning", "problem_solving"],
                "A soil-moisture sensor gives readings that differ sharply from nearby sensors. What checks would you perform before acting on the reading?",
                "I would check whether the sensor is installed at the expected depth and whether its connection and power supply are stable. I would inspect the sensor for damage or contamination and compare its reading with recent measurements and field conditions. I would not immediately change irrigation based on one unusual value. If the difference remained, I would flag the sensor for calibration or replacement under the maintenance procedure.",
            ),
        ],
    },
    {
        "name": "case_problem_solving",
        "format": "case_problem_solving",
        "intents": ["assess_problem_solving", "assess_prioritization"],
        "evidence": [
            "reasoning",
            "constraints_and_tradeoffs",
            "action_taken",
            "outcome",
            "measurable_result",
        ],
        "items": [
            (
                "business_and_operations",
                "Bank Branch Operations Analyst",
                "mid_level",
                "complex",
                "banking_financial_services_and_insurance",
                "experienced_lateral_recruitment",
                ["analytical_reasoning", "problem_solving", "customer_orientation"],
                "A bank branch has seen its average customer waiting time rise over three months. How would you investigate and improve the situation?",
                "I would first check whether the increase occurs at particular times, counters, or service types. I would review queue and transaction data, but also observe the process because the recorded timestamps may not explain every delay. I would separate demand peaks from process bottlenecks, test a change such as appointment triage or clearer document checks, and compare waiting time and service errors before and after. I would also check that faster service does not reduce access for customers who need assistance.",
            ),
            (
                "product_and_design",
                "E-commerce Product Analyst",
                "mid_level",
                "complex",
                "retail_and_ecommerce",
                "experienced_lateral_recruitment",
                ["analytical_reasoning", "customer_orientation", "decision_making"],
                "An online retailer has a rising return rate in one product category. What analysis would you conduct before recommending a change?",
                "I would segment returns by product, seller, reason, customer region, and time period. I would compare descriptions and images with customer feedback and check whether the increase is concentrated in particular sizes or batches. I would avoid assuming that all returns have the same cause. I would then test a targeted intervention, such as clearer sizing information or supplier inspection, and monitor both return rate and conversion so that one metric does not improve at the expense of another.",
            ),
            (
                "business_and_operations",
                "Hospital Operations Analyst",
                "mid_level",
                "complex",
                "healthcare",
                "experienced_lateral_recruitment",
                [
                    "analytical_reasoning",
                    "planning_and_organization",
                    "problem_solving",
                ],
                "A hospital has a high rate of missed outpatient appointments. How would you determine the causes and evaluate possible improvements?",
                "I would examine missed appointments by clinic, time, lead time between booking and appointment, and available patient contact information. I would speak with administrative teams to understand cancellation and rescheduling processes. Possible explanations could include transport, reminder timing, booking practices, or changes in patient circumstances. I would pilot a reminder and easy rescheduling process in one clinic, then compare attendance and administrative workload with a suitable baseline.",
            ),
            (
                "engineering_and_manufacturing",
                "Manufacturing Quality Analyst",
                "mid_level",
                "complex",
                "manufacturing",
                "experienced_lateral_recruitment",
                ["analytical_reasoning", "quality_orientation", "problem_solving"],
                "A factory sees a rise in defects on one production line, but the defect rate on other lines is stable. How would you investigate?",
                "I would confirm that the inspection method and defect definitions are consistent across lines. I would then compare the affected line's materials, machine settings, operator shifts, maintenance events, and recent process changes. I would look for a pattern before assigning a cause. Any containment action should follow the quality procedure. After identifying a likely cause, I would test the corrective action and check whether the defect rate remains lower over an appropriate period.",
            ),
            (
                "business_and_operations",
                "Logistics Operations Analyst",
                "mid_level",
                "complex",
                "logistics_and_transport",
                "experienced_lateral_recruitment",
                ["systems_thinking", "prioritization", "analytical_reasoning"],
                "A delivery network is missing its promised delivery windows in two regions. What information would you analyse and what would you try first?",
                "I would compare promised and actual delivery times by route, depot, carrier, day, and shipment type. I would separate dispatch delays from time spent in transit and failed delivery attempts. I would speak with the local teams to check whether the data reflects road conditions or process issues. I would choose a limited intervention based on the main cause, then measure on-time delivery and cost together rather than optimise only for speed.",
            ),
            (
                "education_and_research",
                "Education Programme Analyst",
                "mid_level",
                "complex",
                "education_and_research",
                "experienced_lateral_recruitment",
                ["analytical_reasoning", "problem_solving", "communication"],
                "An online learning programme has low completion rates despite strong enrolment. How would you investigate the problem?",
                "I would define what completion means and check whether enrolment includes people who never started. I would examine progress by course module, device, learner schedule, and time since enrolment. I would also collect learner feedback and speak with instructors. I would test a focused change, such as shorter modules or clearer progress guidance, and track completion alongside learning outcomes. A higher completion rate alone would not prove that learners understood the material.",
            ),
            (
                "public_sector_and_policy",
                "Municipal Programme Analyst",
                "mid_level",
                "complex",
                "public_administration",
                "government_recruitment",
                ["systems_thinking", "stakeholder_management", "problem_solving"],
                "A municipal office receives repeated complaints about irregular water supply in several neighbourhoods. How would you structure the investigation?",
                "I would map complaints by location and time, then compare them with supply schedules, maintenance records, and available pressure or service data. I would check whether the reporting channel misses residents who do not use digital services. I would coordinate with the relevant field teams to verify conditions and identify infrastructure or scheduling issues. I would publish a clear action status and monitor whether complaints reduce after the intervention, while retaining a route for unresolved cases.",
            ),
            (
                "business_and_operations",
                "Retail Inventory Analyst",
                "mid_level",
                "applied",
                "retail_and_ecommerce",
                "experienced_lateral_recruitment",
                [
                    "analytical_reasoning",
                    "planning_and_organization",
                    "decision_making",
                ],
                "A retailer frequently runs out of popular products while holding excess stock of slower-moving items. How would you approach the problem?",
                "I would review demand patterns, replenishment lead times, minimum order quantities, seasonality, and stock accuracy. I would distinguish a forecasting problem from delays in supplier replenishment or errors in inventory records. I would test revised reorder settings for a small product group and monitor availability, stockholding cost, and obsolete inventory. I would involve store teams because recorded stock may not always match what is physically available.",
            ),
        ],
    },
    {
        "name": "motivation_reflection",
        "format": "reflective_learning",
        "intents": ["explore_motivation", "assess_reflection"],
        "evidence": [
            "task_or_objective",
            "reasoning",
            "reflection",
            "learning",
        ],
        "items": [
            (
                "software_engineering",
                "Graduate Software Engineer",
                "entry",
                "foundational",
                "information_technology",
                "campus_fresher_recruitment",
                ["learning_agility", "technical_knowledge", "communication"],
                "What attracts you to software engineering, and what have you done recently to explore this interest?",
                "I became interested in software development while working on a small college project. I liked that I could build something, test it, and see where it failed. Recently I have been learning Python and trying small exercises, although I have not completed a large independent project yet. I want a role where I can learn development practices from experienced engineers and contribute to real tasks.",
            ),
            (
                "data_and_ai",
                "Junior Data Analyst",
                "entry",
                "applied",
                "information_technology",
                "campus_fresher_recruitment",
                ["learning_agility", "analytical_reasoning", "reflective_practice"],
                "Describe a skill you recently learned independently. How did you decide what to learn and how did you check your progress?",
                "I wanted to understand SQL joins because I was struggling to combine tables in a practice dataset. I read documentation, tried examples, and made a small database with sample customer and order tables. At first I used joins without checking whether they created duplicate rows. I later compared row counts and learned to inspect the keys. I can now write basic joins, but I still need practice with more complex queries.",
            ),
            (
                "human_resources",
                "HR Generalist",
                "mid_level",
                "applied",
                "general_cross_functional",
                "experienced_lateral_recruitment",
                ["communication", "learning_agility", "professional_responsibility"],
                "Tell me about feedback that was difficult to receive and what you did with it.",
                "A manager once told me that my onboarding updates contained too much detail and were difficult to scan. I initially felt that the detail showed I had covered everything. I asked which information was most useful, then changed the update into a short status summary with a separate list of pending actions. The manager found it easier to use. I still include detail where a decision depends on it, but I try to make the main message clear first.",
            ),
            (
                "finance_and_accounting",
                "Accounts Executive",
                "mid_level",
                "applied",
                "banking_financial_services_and_insurance",
                "experienced_lateral_recruitment",
                ["accountability", "quality_orientation", "reflective_practice"],
                "How do you maintain accuracy when financial work becomes repetitive or time-sensitive?",
                "I use a checklist for recurring tasks and try not to rely on memory. When the workload increases, I prioritise entries with deadlines or higher risk and keep a record of what remains. I have occasionally found that checking the same type of item repeatedly makes me less attentive, so I take a short break between batches when possible. I would like to improve how I use automated checks, but I have not yet implemented one myself.",
            ),
            (
                "product_and_design",
                "Junior UX Designer",
                "early_career",
                "applied",
                "information_technology",
                "career_transition",
                ["customer_orientation", "learning_agility", "critical_thinking"],
                "What kind of design problem motivates you, and how would you know whether your solution helped users?",
                "I am interested in problems where people struggle to complete a task because the interface is unclear. I would start by understanding the user and the task, then examine where people hesitate or make mistakes. I would compare the current experience with a prototype through usability sessions. I would also be careful not to rely only on whether users say they like the design; task completion and observed difficulties matter too.",
            ),
            (
                "sales_and_customer_success",
                "Sales Executive",
                "mid_level",
                "applied",
                "retail_and_ecommerce",
                "experienced_lateral_recruitment",
                ["customer_orientation", "ethical_judgment", "goal_setting"],
                "How do you stay motivated to meet sales targets while maintaining an honest relationship with customers?",
                "Targets give me a clear way to organise my work, but I do not think a sale is useful if the customer has been promised something the product cannot deliver. I try to understand what the customer needs and explain limitations before discussing the next step. In a previous role I lost a potential sale because the product did not meet a requested requirement. I would rather explain that than create a problem after purchase.",
            ),
            (
                "engineering_and_manufacturing",
                "ITI Maintenance Technician",
                "early_career",
                "applied",
                "automotive",
                "iti_and_vocational_recruitment",
                ["learning_agility", "technical_knowledge", "quality_orientation"],
                "How do you keep your practical skills current when equipment or work procedures change?",
                "I usually read the equipment manual and ask an experienced technician to demonstrate a new procedure. I prefer to practise under supervision before working independently. I also keep notes about common faults and the approved checks. I have not attended a formal refresher course recently, so I would like to understand which training is available for the equipment used by the employer.",
            ),
            (
                "business_and_operations",
                "Operations Manager",
                "manager",
                "complex",
                "logistics_and_transport",
                "experienced_lateral_recruitment",
                ["strategic_thinking", "reflective_practice", "team_leadership"],
                "Describe a professional decision you would approach differently today. What changed in your thinking?",
                "I once centralised the approval of routine operational requests because I wanted better control. It reduced inconsistent decisions, but it also delayed work when I was unavailable. Looking back, I should have separated low-risk decisions from exceptions and given team leads clear authority for routine cases. I now try to consider how a control affects response time as well as consistency.",
            ),
        ],
    },
]


def make_uuid(sample_id: str, record_type: str):
    return uuid5(NAMESPACE_URL, f"{PILOT_ID}:{sample_id}:{record_type}")


def write_jsonl(path: Path, records: list) -> None:
    path.write_text(
        "".join(
            json.dumps(record.model_dump(mode="json"), ensure_ascii=False) + "\n"
            for record in records
        ),
        encoding="utf-8",
    )


def main() -> None:
    taxonomy, _india = load_taxonomy_files(ROOT)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    packets = OUTPUT / "reviewer_packets"
    packets.mkdir(parents=True, exist_ok=True)

    created_at = datetime.now(UTC)
    questions = []
    answers = []
    items = []

    for group in GROUPS:
        for row in group["items"]:
            (
                job_family,
                job_role,
                seniority,
                difficulty,
                industry,
                employment_context,
                competencies,
                question_text,
                answer_text,
            ) = row

            sample_number = len(items) + 1
            sample_id = f"HA001-{sample_number:03d}"

            provenance = ProvenanceRecord(
                origin_type="synthetic_scenario",
                generation_method="human_authored",
                pipeline_version="0.1.0",
                created_at=created_at,
                review_status="unreviewed",
            )

            question = QuestionRecord(
                question_id=make_uuid(sample_id, "question"),
                question_text=question_text,
                language="en",
                question_format=group["format"],
                question_intents=group["intents"],
                job_family=job_family,
                job_role=job_role,
                seniority_level=seniority,
                difficulty_level=difficulty,
                competency_ids=competencies,
                expected_evidence_types=group["evidence"],
                industry_sector=industry,
                country_code="IN",
                region_profile_id="india",
                employment_context=employment_context,
                provenance=provenance,
            )

            answer = AnswerRecord(
                answer_id=make_uuid(sample_id, "answer"),
                question_id=question.question_id,
                response_text=answer_text,
                language="en",
                provenance=provenance,
            )

            validate_question_taxonomy(question, taxonomy)

            questions.append(question)
            answers.append(answer)

            items.append(
                {
                    "pilot_item_id": sample_id,
                    "sample_group": group["name"],
                    "question": question,
                    "answer": answer,
                }
            )

    if len(items) != 40:
        raise RuntimeError(f"Expected 40 pilot items, created {len(items)}")

    write_jsonl(OUTPUT / "questions.jsonl", questions)
    write_jsonl(OUTPUT / "answers.jsonl", answers)

    preview_fields = [
        "pilot_item_id",
        "sample_group",
        "question_id",
        "answer_id",
        "job_family",
        "job_role",
        "seniority_level",
        "difficulty_level",
        "industry_sector",
        "employment_context",
        "question_format",
        "question_text",
        "answer_text",
    ]

    preview_path = OUTPUT / "pilot_items.csv"
    with preview_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=preview_fields, lineterminator="\n")
        writer.writeheader()

        for item in items:
            q = item["question"]
            a = item["answer"]
            writer.writerow(
                {
                    "pilot_item_id": item["pilot_item_id"],
                    "sample_group": item["sample_group"],
                    "question_id": str(q.question_id),
                    "answer_id": str(a.answer_id),
                    "job_family": q.job_family,
                    "job_role": q.job_role,
                    "seniority_level": q.seniority_level,
                    "difficulty_level": q.difficulty_level,
                    "industry_sector": q.industry_sector,
                    "employment_context": q.employment_context,
                    "question_format": q.question_format,
                    "question_text": q.question_text,
                    "answer_text": a.response_text,
                }
            )

    # Reviewers receive identical content in independently shuffled order.
    annotation_fields = [
        "pilot_item_id",
        "question_id",
        "answer_id",
        "job_family",
        "job_role",
        "seniority_level",
        "difficulty_level",
        "industry_sector",
        "employment_context",
        "question_format",
        "question_text",
        "answer_text",
    ]

    for dimension in DIMENSIONS:
        annotation_fields.extend(
            [
                f"{dimension}_status",
                f"{dimension}_score",
                f"{dimension}_rationale",
            ]
        )

    annotation_fields.extend(
        [
            "evidence_items_json",
            "overall_quality_label",
            "overall_quality_rationale",
            "confidence",
            "uncertainty_notes",
            "annotation_duration_seconds",
            "annotated_at",
        ]
    )

    for reviewer_number in (1, 2):
        reviewer_items = list(items)
        random.Random(20261219 + reviewer_number).shuffle(reviewer_items)

        packet_path = packets / f"reviewer_{reviewer_number:02d}.csv"

        with packet_path.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=annotation_fields, lineterminator="\n")
            writer.writeheader()

            for item in reviewer_items:
                q = item["question"]
                a = item["answer"]

                row = {
                    "pilot_item_id": item["pilot_item_id"],
                    "question_id": str(q.question_id),
                    "answer_id": str(a.answer_id),
                    "job_family": q.job_family,
                    "job_role": q.job_role,
                    "seniority_level": q.seniority_level,
                    "difficulty_level": q.difficulty_level,
                    "industry_sector": q.industry_sector,
                    "employment_context": q.employment_context,
                    "question_format": q.question_format,
                    "question_text": q.question_text,
                    "answer_text": a.response_text,
                    "evidence_items_json": "",
                    "overall_quality_label": "",
                    "overall_quality_rationale": "",
                    "confidence": "",
                    "uncertainty_notes": "",
                    "annotation_duration_seconds": "",
                    "annotated_at": "",
                }

                for dimension in DIMENSIONS:
                    row[f"{dimension}_status"] = ""
                    row[f"{dimension}_score"] = ""
                    row[f"{dimension}_rationale"] = ""

                writer.writerow(row)

    guide_source = ROOT / "docs" / "annotation" / "REVIEWER_GUIDE.md"
    guide_destination = OUTPUT / "REVIEWER_GUIDE.md"
    guide_destination.write_text(
        guide_source.read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    manifest = {
        "pilot_id": PILOT_ID,
        "pilot_version": "0.1.0",
        "rubric_version": "0.1.0",
        "schema_version": "0.1.0",
        "created_at": created_at.isoformat(),
        "status": "planned_for_independent_annotation",
        "synthetic_only": True,
        "answer_quality_labels_in_source": False,
        "reference_scores_in_source": False,
        "model_identity_visible_to_reviewers": False,
        "reviewer_count_target": 2,
        "items_per_reviewer": 40,
        "total_question_answer_pairs": len(items),
        "category_counts": {group["name"]: len(group["items"]) for group in GROUPS},
        "languages": ["en"],
        "country_context": ["IN"],
        "dimensions": DIMENSIONS,
        "files": [
            "questions.jsonl",
            "answers.jsonl",
            "pilot_items.csv",
            "REVIEWER_GUIDE.md",
            "reviewer_packets/reviewer_01.csv",
            "reviewer_packets/reviewer_02.csv",
        ],
    }

    (OUTPUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )

    print("INTERVIEW-X human annotation pilot created.")
    print(f"Pilot: {PILOT_ID}")
    print(f"Question records: {len(questions)}")
    print(f"Answer records: {len(answers)}")
    print("Category distribution:")

    for category, count in manifest["category_counts"].items():
        print(f"  {category}: {count}")

    print("Reviewer packets: 2 x 40 blank annotation rows")
    print("Answer-quality labels: none")
    print(f"Output: {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
