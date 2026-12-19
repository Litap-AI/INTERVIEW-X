# INTERVIEW-X Taxonomy Design

**Version:** 0.1.0  
**Status:** Draft

## Objective

Create a reusable, multidimensional classification system for interview
questions, answers, competencies, evidence, psychology mappings, and
multi-turn conversations.

## Core design decision

A question must not be restricted to one broad category.

Each question can have several independent attributes:

- Format: what kind of question is being asked?
- Intent: what information or reasoning is being elicited?
- Competency: what job-related capability is relevant?
- Context: which role, job family, seniority, and interview stage apply?
- Difficulty: how complex is the question itself?
- Evidence: what information would support an evaluation?
- Follow-up intent: what should the next interviewer turn accomplish?

## Example

Question:

"Describe a time you had to resolve a disagreement between two
colleagues working on the same project."

Possible annotations:

- Format: behavioral_past
- Intent: elicit_past_evidence
- Competency: conflict_management
- Evidence: situation_context, personal_contribution, action_taken,
  reasoning, outcome, reflection
- Follow-up intent: probe_personal_contribution
- Difficulty: applied

These labels are illustrative. Final annotations require a documented
annotation guide and review process.

## Answer evaluation

Answers will be assessed on separate dimensions, including relevance,
specificity, reasoning, evidence, outcomes, reflection, and clarity.

A single universal ideal answer is not assumed. Multiple valid responses
may demonstrate the same competency.

The quality label is an annotation of the response to a particular
question and context. It is not a rating of the candidate as a person.

## Psychology safeguards

Psychological theories may inform the interpretation and organisation
of interview evidence.

Every mapping must document its theoretical reference, proposed
observable indicators, alternative explanations, and limitations.

The initial dataset does not claim psychometric validity and must not
diagnose personality, mental-health conditions, or hiring suitability.

## Research foundations

1. Campion, M. A., Palmer, D. K., & Campion, J. E. (1997).
   A review of structure in the selection interview.
   Personnel Psychology, 50(3), 655-702.
   https://doi.org/10.1111/j.1744-6570.1997.tb00709.x

2. Campion, M. A., Pursell, E. D., & Brown, B. K. (1988).
   Structured interviewing: Raising the psychometric properties
   of the employment interview.
   Personnel Psychology, 41.
   https://doi.org/10.1111/j.1744-6570.1988.tb00630.x

3. McDaniel, M. A., Morgeson, F. P., Finnegan, E. B.,
   Campion, M. A., & Braverman, E. P. (2001).
   Use of situational judgment tests to predict job performance:
   A clarification of the literature.
   Journal of Applied Psychology, 86(4), 730-740.
   https://doi.org/10.1037/0021-9010.86.4.730

4. U.S. Office of Personnel Management.
   Structured Interviews.
   https://www.opm.gov/policy-data-oversight/assessment-and-selection/
   other-assessment-methods/structured-interviews/

## Important distinction

Situational interview questions and situational judgment tests are
related but are not interchangeable assessment formats. INTERVIEW-X
will identify the actual format used by each record.

## Versioning

This taxonomy is a draft. Changes to identifiers or definitions must
be versioned and documented. Existing identifiers should not be
silently repurposed.
