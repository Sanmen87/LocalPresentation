import { QueryClient,QueryClientProvider } from '@tanstack/react-query'
import { afterEach,expect,it,vi } from 'vitest'
import { cleanup,fireEvent,render,screen,waitFor } from '@testing-library/react'
import { EditorAIActions } from './EditorAIActions'
import { useStudio } from '../store'
import { api } from '../api'
import type { Presentation } from '../types'
vi.mock('../api',()=>({api:vi.fn()}))
const deck={schema_version:'1.12',project_id:'project',title:'Current',language:'ru',width:1280,height:720,theme:{name:'editorial',font:'Arial',background:'#FFFFFF',foreground:'#222222',accent:'#663399',surface:'#EEEEEE'},generation:{},slides:[{id:'slide',title:'Exact title',layout:'custom',notes:'',source_ids:[],elements:[]}]} as Presentation
afterEach(()=>{cleanup();vi.clearAllMocks()})
it('requests draft tools by default, shows steps and applies only after the explicit button',async()=>{
  useStudio.setState({language:'ru'});const apply=vi.fn()
  vi.mocked(api).mockResolvedValue({slide:{...deck.slides[0],title:'Exact title'},element_id:null,mock:true,provider:'mock',tool_trace:[{tool:'add_image_block',error:false,summary:'placeholder'}]})
  render(<QueryClientProvider client={new QueryClient()}><EditorAIActions projectId="project" revision={2} deck={deck} slide={deck.slides[0]} elementId="" disabled={false} onApply={apply} onError={vi.fn()} onPending={vi.fn()}/></QueryClientProvider>)
  fireEvent.click(screen.getByRole('button',{name:'Перегенерировать слайд'}))
  fireEvent.change(screen.getByRole('textbox'),{target:{value:'Добавь фото и перекомпонуй'}})
  fireEvent.click(screen.getByRole('button',{name:'Предложить вариант'}))
  await waitFor(()=>expect(api).toHaveBeenCalled())
  expect(vi.mocked(api).mock.calls[0][2]).toMatchObject({method:'tools',revision:2,element_id:null})
  expect(apply).not.toHaveBeenCalled()
  expect(await screen.findByText('Шаги редактирования')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button',{name:'Применить вариант'}));expect(apply).toHaveBeenCalledTimes(1)
})
