import type { DeckVisualPlan,DeckQualityReport } from '../types'
import { useStudio } from '../store'

const reasons:Record<string,string>={
 global_grammar_incompatible_with_actual_semantic_groups:'Смысловые группы требуют другого представления',
 global_icon_concepts_need_local_ordered_group_binding:'Иконки сопоставляются с конкретными группами на этапе композиции',
 semantic_role_interprets_generic_title_attention:'Акцент уточнён по назначению слайда',
 preferred_geometry_invalid:'Предпочтительный макет не прошёл проверку читаемости или границ',
 preferred_grammar_invalid_or_lower_measured_score:'Выбрано другое представление после проверки читаемости',
 higher_measured_readability_or_rhythm_score:'Другой вариант лучше по измеренной читаемости и ритму',
 preferred_family_incompatible_with_media_or_budget:'Предпочтительный макет не подходит для доступных медиа или групп',
 native_chart_series_unavailable_preserved_approved_numeric_text:'Числовой текст сохранён; построение произвольных рядов данных недоступно',
 optional_raster_declined_by_semantic_planner_no_existing_media_removed:'Выбран вариант без необязательного изображения',
 existing_or_required_media_preserved_over_soft_resource_preference:'Существующее или обязательное изображение сохранено',
 requested_semantic_icons_not_applicable_to_actual_native_structure:'Для выбранной структуры дополнительные иконки не применены'
}

const names:Record<string,string>={cover:'Титульный',section_opener:'Начало раздела',narrative_introduction:'Введение',problem:'Проблема',key_question:'Ключевой вопрос',explanation:'Объяснение',comparison:'Сравнение',process:'Процесс',example:'Пример',evidence:'Доказательство',metric:'Показатель',warning:'Предупреждение',key_takeaway:'Главный вывод',summary:'Итоги',exercise:'Упражнение',call_to_action:'Призыв к действию',closing:'Завершение',hero_image:'Главное изображение',supporting_image:'Дополнительное изображение',semantic_icons:'Смысловые иконки',native_diagram:'Редактируемая схема',data_visualization:'Исходные числовые данные',typography_only:'Типографика',none:'Без визуального ресурса'}
export function DeckScenario({plan,quality}:{plan:DeckVisualPlan;quality?:DeckQualityReport|null}) {
 const ru=useStudio(s=>s.language)==='ru',name=(s:string)=>ru?names[s]||s:s,reason=(s:string)=>ru?reasons[s]||'Решение уточнено после проверки композиции':s.replaceAll('_',' ')
 return <section aria-label={ru?'Визуальный сценарий':'Visual scenario'}><h3>{ru?'Визуальный сценарий':'Visual scenario'}</h3><p>{plan.storytelling_strategy}</p><p>{plan.consistency_requirements}</p><p>{plan.media_strategy}</p>
 <ol>{plan.slides.map(s=>{const actual=quality?.slides.find(r=>r.slide_position===s.slide_position);return <li key={s.slide_position}><strong>{s.slide_position}. {name(s.narrative_role)}</strong><p>{s.design_reason}</p><p>{s.preferred_compositions.join(' / ')} · {s.preferred_grammar} · {name(s.resource.kind)}</p>{s.resource.purpose&&<p>{s.resource.purpose}</p>}{!!s.icons.length&&<p>{ru?'Иконки':'Icons'}: {s.icons.join(', ')}</p>}{actual&&<p>{ru?'Выбрано':'Selected'}: {actual.family} · {actual.grammar} · {name(actual.actual_resource||s.resource.kind)}{actual.deviations.length>0&&` · ${ru?'Отклонения от предпочтений':'Preference deviations'}: ${actual.deviations.map(d=>reason(d.reason)).join('; ')}`}</p>}</li>})}</ol>
 {quality&&<><p>{ru?'Слайды со смысловыми иконками':'Slides with semantic icons'}: {quality.facts.semantic_icon_slides}</p>{!!quality.potential_monotonous_sections.length&&<p>{ru?'Возможные повторы (эвристика, проверьте по смыслу)':'Potential repetitions (heuristic; review meaning)'}: {quality.potential_monotonous_sections.map(s=>s.positions.join('–')).join(', ')}</p>}{!!quality.placement_reviews.length&&<p>{ru?'Проверьте переносы и ширину колонок на слайдах':'Review wrapping and column widths on slides'}: {quality.placement_reviews.map(s=>s.slide_position).join(', ')}</p>}</>}
 </section>
}
