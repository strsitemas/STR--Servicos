from pathlib import Path
import contextlib,io,json,os,subprocess,sys,tempfile,time,unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from str_wizard.core import Context,Blocked,CommandError,Redactor,Lock,RETRY,atomic_json,digest,install_files,matches,close_local

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.home=Path(self.tmp.name)
        self.root=self.home/'repo';self.root.mkdir();self.store=self.home/'state'
        self.output=io.StringIO();self.redirect=contextlib.redirect_stdout(self.output);self.redirect.__enter__()
    def tearDown(self):self.redirect.__exit__(None,None,None);self.tmp.cleanup()
    def ctx(self,module='test',**kwargs):return Context(self.root,self.store,module,**kwargs)
    def git(self,*args,cwd=None):
        return subprocess.run(['git',*args],cwd=cwd or self.root,text=True,check=True,capture_output=True).stdout.strip()
    def init_git(self):
        self.git('init','-b','feature/core');self.git('config','user.name','STR Test');self.git('config','user.email','test@example.invalid');self.git('config','commit.gpgsign','false');self.git('config','tag.gpgsign','false')
        (self.root/'a.py').write_text('print("old")\n');(self.root/'other.txt').write_text('original\n')
        self.git('add','a.py','other.txt');self.git('commit','-m','baseline')
    def test_checkpoint_atomic_and_lock_exclusion(self):
        atomic_json(self.store/'value.json',{'ok':True})
        self.assertEqual(json.loads((self.store/'value.json').read_text()),{'ok':True})
        with Lock(self.store/'lock'):
            with self.assertRaises(Blocked):
                with Lock(self.store/'lock'):pass
        with Lock(self.store/'lock'):pass
    def test_verification_cache_invalidation(self):
        ctx=self.ctx();count=[]
        for fp in ['one','one','two']:ctx.step('verify',fp,lambda:count.append(1) or {'ok':True})
        self.assertEqual(len(count),2)
        self.assertEqual(ctx.state['steps']['verify']['fingerprint'],'two')
    def test_uncertain_mutation_reconciles_without_repeating(self):
        ctx=self.ctx();marker=self.root/'marker'
        def mutate():marker.write_text('done');raise RuntimeError('after effect')
        with self.assertRaises(RuntimeError):ctx.step('effect','fp',mutate,effect='local')
        self.assertEqual(ctx.state['steps']['effect']['status'],'uncertain')
        other=self.ctx()
        with self.assertRaises(Blocked):other.step('effect','fp',lambda:self.fail('must not repeat'),effect='local')
        result=other.step('effect','fp',lambda:self.fail('must not repeat'),effect='local',reconcile=lambda _: {'exists':marker.exists()})
        self.assertEqual(result,{'exists':True})
    def test_explicit_safe_retry_and_changed_mutation_blocked(self):
        ctx=self.ctx()
        with self.assertRaises(RuntimeError):ctx.step('effect','fp',lambda:(_ for _ in ()).throw(RuntimeError()),effect='local')
        with self.assertRaises(Blocked):ctx.step('effect','changed',lambda:self.fail(),effect='local',reconcile=lambda _:RETRY)
        self.assertEqual(ctx.step('effect','fp',lambda:3,effect='local',reconcile=lambda _:RETRY),3)
        with self.assertRaises(Blocked):ctx.step('effect','changed',lambda:self.fail(),effect='local')
    def test_redaction_before_diagnostics_and_state(self):
        secret='re_'+'X'*40;ctx=self.ctx(secrets=[secret]);ctx.redactor.add('known'+'Password987')
        code='import sys; print(sys.stdin.read(),flush=True); raise SystemExit(7)'
        with self.assertRaises(CommandError):ctx.step('failure','fp',lambda:ctx.command([sys.executable,'-c',code],input=secret+' knownPassword987'))
        contents='\n'.join(p.read_text() for p in self.store.rglob('*') if p.is_file())
        self.assertNotIn(secret,contents);self.assertNotIn('knownPassword987',contents)
        self.assertEqual(ctx.redactor.public({'password':'unknown private','nested':{'API_KEY':'not_registered'}}),{'password':'[SEGREDO]','nested':{'API_KEY':'[SEGREDO]'}})
        self.assertIn('Código: 7',contents);self.assertIn('[SEGREDO]',contents)
    def test_known_secret_argv_rejected_before_execution(self):
        secret='token_'+'a'*40;ctx=self.ctx(secrets=[secret])
        with self.assertRaises(Blocked):ctx.command([sys.executable,'-c','print("no")',secret])
    def test_timeout_kills_process_group(self):
        ctx=self.ctx();marker=self.root/'child'
        child='import time,pathlib;time.sleep(0.5);pathlib.Path('+repr(str(marker))+').write_text("late")'
        parent='import subprocess,sys,time;subprocess.Popen([sys.executable,"-c",'+repr(child)+']);time.sleep(5)'
        with self.assertRaises(CommandError):ctx.command([sys.executable,'-c',parent],timeout=0.1)
        time.sleep(0.7);self.assertFalse(marker.exists())
    def test_local_policy_rejects_remote_mutations(self):
        ctx=self.ctx()
        for args in [['git','push'],['vercel','deploy'],['neon','branches','create']]:
            with self.assertRaises(Blocked):ctx.command(args)
        with self.assertRaises(Blocked):ctx.step('prod','x',lambda:None,effect='production')
    def test_hml_requires_explicit_authorizer_and_rejects_production(self):
        ctx=self.ctx('hml',allowed=('read','verify','local','git_local','hml_write'))
        with self.assertRaises(Blocked):ctx.command([sys.executable,'-c','print("blocked")'],effect='hml_write')
        command=[sys.executable,'-c','print("bound-hml")']
        ctx.hml_authorizer=lambda args:args==command
        self.assertEqual(ctx.command(command,effect='hml_write').stdout.strip(),'bound-hml')
        for args in [['vercel','deploy','--environment','production'],['vercel','deploy','--prod']]:
            with self.assertRaises(Blocked):ctx.command(args,effect='hml_write')
    def test_destructive_command_help_is_read_only(self):
        ctx=self.ctx('help')
        for tool,subcommands in [('neon',['branches','create']),('vercel',['deploy'])]:
            exe=self.root/tool
            exe.write_text('#!'+sys.executable+'\nimport sys\nassert sys.argv[-1] == "--help"\nprint("--parent --no-compute --no-secrets --environment --env")\n')
            exe.chmod(0o700)
            response=ctx.command([str(exe),*subcommands,'--help'])
            self.assertIn('--parent',response.stdout)
            with self.assertRaises(Blocked):ctx.command([str(exe),*subcommands])
            with self.assertRaises(Blocked):ctx.command([str(exe),*subcommands,'--name','x','--help'])
    def test_capability_cache_and_missing_flag(self):
        ctx=self.ctx();counter=self.root/'counter';counter.write_text('0')
        help_code='from pathlib import Path;p=Path('+repr(str(counter))+');p.write_text(str(int(p.read_text())+1));print("--needed")'
        for version in ['1.0','1.0','2.0']:
            ctx.probe('fake',[sys.executable,'-c','print('+repr(version)+')'],[sys.executable,'-c',help_code],['--needed'])
        self.assertEqual(counter.read_text(),'2')
        with self.assertRaises(Blocked):ctx.probe('missing',[sys.executable,'-c','print("1")'],[sys.executable,'-c','print("--other")'],['--needed'])
    def test_install_prevalidates_all_files_and_rejects_symlink(self):
        ctx=self.ctx();(self.root/'old').write_text('original')
        files={'new':{'text':'new','old':None},'old':{'text':'changed','old':'wrong'}}
        with self.assertRaises(Blocked):install_files(ctx,files)
        self.assertFalse((self.root/'new').exists());self.assertEqual((self.root/'old').read_text(),'original')
        (self.root/'link').symlink_to(self.root/'old')
        with self.assertRaises(Blocked):install_files(ctx,{'link':{'text':'changed','old':digest(b'original')}})
    def test_file_install_backup_and_idempotence(self):
        ctx=self.ctx();(self.root/'old').write_text('before');(self.root/'old').chmod(0o750)
        files={'old':{'text':'after','old':digest(b'before')},'new':{'text':'new','old':None}}
        result=install_files(ctx,files);self.assertEqual(result['changed'],2);self.assertEqual((self.root/'old').stat().st_mode & 0o777,0o750)
        self.assertEqual((Path(result['backup'])/'old').read_text(),'before');self.assertTrue(matches(self.root,files))
        self.assertEqual(install_files(ctx,files)['changed'],0)
    def test_legacy_adoption_has_explicit_provenance(self):
        ctx=self.ctx();ctx.adopt('unit','fp',{'source':'legacy.json','sha256':'abc'})
        self.assertEqual(ctx.step('unit','fp',lambda:self.fail('must not repeat')) ,{'imported':True})
        self.assertIn('not_recorded',ctx.state['steps']['unit']['runtime_history'])
    def test_git_scope_bundle_restore_and_resume(self):
        self.init_git();old=self.git('rev-parse','HEAD')
        (self.root/'a.py').write_text('print("new")\n');(self.root/'other.txt').write_text('unrelated\n');self.git('add','other.txt')
        (self.root/'.env.private').write_text('must not be bundled')
        ctx=self.ctx('closure');result=close_local(ctx,['a.py'],'local module','str/test',self.home/'backups')
        self.assertNotEqual(old,result['commit']);self.assertEqual(self.git('show','HEAD:other.txt'),'original')
        self.assertEqual(self.git('diff','--cached','--name-only'),'other.txt')
        restored=self.home/'restored';self.git('clone','--branch',result['tag'],result['bundle']['path'],str(restored),cwd=self.home)
        self.assertEqual((restored/'a.py').read_text(),'print("new")\n');self.assertFalse((restored/'.env.private').exists())
        for key in ['commit_local','tag_local','backup_git']:ctx.state['steps'][key]['status']='uncertain'
        ctx.save();again=close_local(ctx,['a.py'],'local module','str/test',self.home/'backups')
        self.assertEqual(again['commit'],result['commit']);self.assertEqual(self.git('rev-parse','HEAD'),result['commit'])
        self.assertEqual(self.git('diff','--cached','--name-only'),'other.txt')
    def test_binary_commit_resume_and_integrity(self):
        self.init_git();image=self.root/'hero.png';original=bytes([137,80,78,71,0,168,255,1])
        image.write_bytes(original);ctx=self.ctx('binary')
        result=close_local(ctx,['hero.png'],'image module','str/image',self.home/'image-backups')
        again=close_local(ctx,['hero.png'],'image module','str/image',self.home/'image-backups')
        self.assertEqual(again['commit'],result['commit'])
        image.write_bytes(original+b'changed')
        with self.assertRaises(Blocked):close_local(ctx,['hero.png'],'image module','str/image',self.home/'image-backups')
        self.assertEqual(self.git('rev-parse','HEAD'),result['commit'])
    def test_git_secret_scan_before_commit(self):
        self.init_git();before=self.git('rev-parse','HEAD');(self.root/'a.py').write_text('key="'+'re_'+'X'*40+'"')
        with self.assertRaises(Blocked):close_local(self.ctx('leak'),['a.py'],'never','str/test',self.home/'backups')
        self.assertEqual(self.git('rev-parse','HEAD'),before)

if __name__=='__main__':unittest.main()
