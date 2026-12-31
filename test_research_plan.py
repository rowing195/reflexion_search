"""研究計畫流程的離線測試，不用金鑰：python -m unittest test_research_plan"""
import unittest
from unittest.mock import patch

import reflexion_LangGragh as app


class ResearchPlanTest(unittest.TestCase):
    def run_flow(self, plan="- A\n- B\n- C", reflections=("資料已充分",), broken=(), is_single=False, max_iter=2, plan_queries=3):
        """假模型和假搜尋跑完整流程，回傳 (介面輸出, 搜尋過的查詢, 每次模型呼叫的 (模板, 輸入))"""
        searches, calls, reflections = [], [], list(reflections)

        def fake_chain(prompt, inputs, model, temp, **kwargs):
            calls.append((prompt, inputs))
            prompt.invoke(inputs)  # 確認模板需要的欄位都有給
            if prompt is app.P_PLAN:
                if isinstance(plan, Exception):
                    raise plan
                return plan
            if prompt is app.P_SEARCH:
                if inputs["query"] in broken:
                    raise RuntimeError("模型逾時")
                return f"整理[{inputs['query']}]"
            if prompt is app.P_REFLECT:
                return reflections.pop(0)
            return "D" if prompt is app.P_IMPROVE else "答案"

        def fake_search(query, count=10):
            searches.append(query)
            return f"原始[{query}]"

        with patch.object(app, "run_chain", fake_chain), patch.object(app, "perform_search", fake_search), \
             patch.object(app, "cache", app.SimpleCache()), patch.object(app.Config, "PLAN_QUERIES", plan_queries):
            return app.run_search_workflow("問題", is_single, max_iter), searches, calls

    def test_first_round_searches_every_planned_query(self):
        (detail, answer, _), searches, calls = self.run_flow()
        self.assertEqual(sorted(searches), ["A", "B", "C"])
        self.assertEqual(answer, "答案")
        self.assertEqual(detail.count("## Round 1"), 3)
        self.assertEqual(len(calls), 7)

    def test_second_round_reflects_on_original_question_and_all_results(self):
        _, searches, calls = self.run_flow(reflections=("缺成本", "資料已充分"))
        self.assertEqual(searches[-1], "D")
        last = [inputs for prompt, inputs in calls if prompt is app.P_REFLECT][-1]
        self.assertEqual(last["query"], "問題")
        for query in "ABCD":
            self.assertIn(f"整理[{query}]", last["processed_search_result"])

    def test_one_failed_query_is_skipped(self):
        (detail, answer, _), _, _ = self.run_flow(broken=("B",))
        self.assertEqual(answer, "答案")
        self.assertNotIn("整理[B]", detail)

    def test_all_failed_queries_show_the_error(self):
        (_, answer, _), _, _ = self.run_flow(broken=("A", "B", "C"))
        self.assertIn("模型逾時", answer)

    def test_unusable_plan_falls_back_to_the_question(self):
        for plan in ("沒有照格式回答", RuntimeError("模型逾時")):
            with self.subTest(plan=plan):
                self.assertEqual(self.run_flow(plan=plan)[1], ["問題"])

    def test_single_search_and_setting_1_do_not_plan(self):
        for options in ({"is_single": True}, {"plan_queries": 1}):
            with self.subTest(options=options):
                _, searches, calls = self.run_flow(**options)
                self.assertEqual(searches, ["問題"])
                self.assertFalse([1 for prompt, _ in calls if prompt is app.P_PLAN])

    def test_parse_plan_removes_duplicates_and_extra_queries(self):
        self.assertEqual(app.parse_plan("好的：\n- A\n- A\n - B\n- \n- C\n- D", 3), ["A", "B", "C"])


if __name__ == "__main__":
    unittest.main()
