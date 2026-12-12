"""Publish current typed contracts without loading models or user project data."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app.schemas import AdaptiveCompositionSpec,CompositionSpec,DesignSelection,Presentation,ReferenceSettings,Storyboard,StyleProfile,TemplateSpec
from app.typography_contracts import TypographyPolicy,TextStyle
from app.schemas import ArtisticCompositionSpec
from app.art_contracts import ArtDirectionProfile,GrammarSpec
from app.director_contracts import DeckVisualPlan,SlideVisualIntent,VisualResource
from app.asset_contracts import AssetPlan,AssetResource,AssetSettings
from app.asset_contracts import AssetPlanV2,AssetResourceV2
from app.image_contracts import QwenImageParameters,VisualAssignment,ImageMedia
from app.image_providers import ImageProviderDescriptor
from app.image_schemas import ImageStart
from app.image_study import StudyParameters
from app.canvas import CanvasSpec
from app.declarative_contracts import GenerativeLayoutPlan


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
    models={'canvas-spec-v1':CanvasSpec,'presentation-ir':Presentation,'design-selection':DesignSelection,'reference-settings':ReferenceSettings,
            'storyboard':Storyboard,'style-profile':StyleProfile,'template-spec-v2':TemplateSpec,'composition-spec-v2':CompositionSpec,
            'composition-spec-v2-1':AdaptiveCompositionSpec,'typography-policy-v2':TypographyPolicy,'text-style-v2':TextStyle,
            'composition-spec-v2-2':ArtisticCompositionSpec,'art-direction-profile-v1':ArtDirectionProfile,'visual-grammar-v1':GrammarSpec,
            'deck-visual-plan-v1':DeckVisualPlan,'slide-visual-intent-v1':SlideVisualIntent,'visual-resource-plan-v1':VisualResource,
            'visual-asset-plan-v1':AssetPlan,'visual-resource-execution-v1-1':AssetResource,'visual-asset-settings-v1':AssetSettings,
            'visual-asset-plan-v2':AssetPlanV2,'visual-resource-execution-v1-2':AssetResourceV2,
            'image-provider-v1':ImageProviderDescriptor,'image-start-v2':ImageStart,'qwen-image-parameters-v1':QwenImageParameters,
            'visual-assignment-v1':VisualAssignment,'image-media-v1':ImageMedia,'qwen-image-study-parameters-v1':StudyParameters,
            'generative-layout-plan-v1':GenerativeLayoutPlan}
    stale=[]
    for name,model in models.items():
        path=ROOT/'examples'/(name+'.schema.json');expected=model.model_json_schema()
        if args.check:
            if not path.exists() or json.loads(path.read_text(encoding='utf-8'))!=expected:stale.append(path.name)
        else:path.write_text(json.dumps(expected,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if stale:raise SystemExit('Outdated schemas: '+', '.join(stale))
    print(('Checked' if args.check else 'Exported')+f' {len(models)} current schemas')


if __name__=='__main__':main()
